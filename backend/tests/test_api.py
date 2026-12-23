import base64

import pytest

from tests.conftest import RECEIVER


def prepare(client, to=RECEIVER, amount=250):
    response = client.post("/api/transactions/prepare", json={"to": to, "amount": amount})
    assert response.status_code == 200, response.text
    return response.json()


def flip_byte(signature_b64: str) -> str:
    raw = bytearray(base64.b64decode(signature_b64))
    raw[0] ^= 0x01
    return base64.b64encode(bytes(raw)).decode()


# ---------- wallet ----------

def test_wallet_missing_then_generated(client):
    response = client.get("/api/wallet")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NO_WALLET"

    created = client.post("/api/keys/generate")
    assert created.status_code == 201
    info = created.json()
    assert info["algorithm"] == "ML-DSA-65"
    assert info["address"].startswith("qg") and len(info["address"]) == 42
    assert client.get("/api/wallet").json()["address"] == info["address"]


def test_responses_never_contain_the_secret_key(wallet_client, tmp_path):
    secret = (tmp_path / "keys" / "mldsa65_secret.key").read_bytes()
    secret_b64 = base64.b64encode(secret).decode()
    for response in (wallet_client.get("/api/wallet"), wallet_client.get("/api/health")):
        assert secret_b64 not in response.text
    prepared = wallet_client.post("/api/transactions/prepare", json={"to": RECEIVER, "amount": 1})
    assert secret_b64 not in prepared.text


def test_generate_refuses_to_overwrite_without_flag(wallet_client):
    response = wallet_client.post("/api/keys/generate")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "WALLET_EXISTS"
    assert wallet_client.post("/api/keys/generate", json={"overwrite": True}).status_code == 201


# ---------- prepare validation ----------

@pytest.mark.parametrize(
    "payload",
    [
        {"to": "0x1234", "amount": 10},
        {"to": "QG" + "b" * 40, "amount": 10},
        {"to": RECEIVER, "amount": 0},
        {"to": RECEIVER, "amount": -5},
        {"to": RECEIVER, "amount": 2.5},
        {"to": RECEIVER, "amount": "250"},
        {"to": RECEIVER, "amount": 1_000_001},
        {"to": RECEIVER},
        {"to": RECEIVER, "amount": 10, "memo": "extra field"},
    ],
)
def test_prepare_rejects_invalid_input(wallet_client, payload):
    response = wallet_client.post("/api/transactions/prepare", json=payload)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR" and error["message"]


def test_validation_messages_are_readable(wallet_client):
    bad_address = wallet_client.post("/api/transactions/prepare", json={"to": "bob", "amount": 1}).json()
    assert bad_address["error"]["message"].startswith("to: Invalid format. A Q-Guard address is 'qg'")
    decimal = wallet_client.post("/api/transactions/prepare", json={"to": RECEIVER, "amount": 2.5}).json()
    assert decimal["error"]["message"] == "amount: Must be a whole number (no decimals)."


def test_prepare_rejects_sending_to_yourself(wallet_client):
    own = wallet_client.get("/api/wallet").json()["address"]
    response = wallet_client.post("/api/transactions/prepare", json={"to": own, "amount": 10})
    assert response.status_code == 422


def test_prepare_without_wallet_returns_404(client):
    response = client.post("/api/transactions/prepare", json={"to": RECEIVER, "amount": 10})
    assert response.status_code == 404


def test_prepare_returns_verified_signed_transaction(wallet_client):
    result = prepare(wallet_client)
    assert result["verified"] is True
    assert result["algorithm"] == "ML-DSA-65"
    assert result["tx"]["amount"] == 250 and result["tx"]["chainId"] == 31337
    assert len(base64.b64decode(result["signature"])) == 3309
    assert len(base64.b64decode(result["publicKey"])) == 1952


# ---------- verify ----------

def test_verify_accepts_untouched_transaction(wallet_client):
    result = prepare(wallet_client)
    response = wallet_client.post("/api/transactions/verify", json={"tx": result["tx"], "signature": result["signature"]})
    assert response.json()["valid"] is True
    assert response.json()["digest"] == result["digest"]


@pytest.mark.parametrize(
    "tamper",
    [
        lambda tx, sig: ({**tx, "amount": 9999}, sig),
        lambda tx, sig: ({**tx, "to": "qg" + "c" * 40}, sig),
        lambda tx, sig: ({**tx, "nonce": "f" * 32}, sig),
        lambda tx, sig: (tx, flip_byte(sig)),
        lambda tx, sig: (tx, "not-base64!!"),
        lambda tx, sig: (tx, base64.b64encode(b"short").decode()),
    ],
    ids=["amount", "receiver", "nonce", "flipped-signature", "bad-base64", "short-signature"],
)
def test_verify_rejects_tampering(wallet_client, tamper):
    result = prepare(wallet_client)
    tx, signature = tamper(result["tx"], result["signature"])
    response = wallet_client.post("/api/transactions/verify", json={"tx": tx, "signature": signature})
    assert response.status_code == 200
    assert response.json()["valid"] is False


def test_verify_with_a_different_public_key_fails(wallet_client, client):
    result = prepare(wallet_client)
    from app.crypto import mldsa

    other = base64.b64encode(mldsa.generate_keypair().public_key).decode()
    body = {"tx": result["tx"], "signature": result["signature"], "publicKey": other}
    assert wallet_client.post("/api/transactions/verify", json=body).json()["valid"] is False


# ---------- submit ----------

def test_submit_records_valid_transaction(wallet_client, ledger):
    result = prepare(wallet_client)
    response = wallet_client.post("/api/transactions/submit", json={"tx": result["tx"], "signature": result["signature"]})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["verified"] is True and body["digest"] == result["digest"]
    assert body["txHash"].startswith("0x")
    assert len(ledger.records) == 1
    assert ledger.records[0]["amount"] == 250


def test_submit_rejects_tampered_amount_and_records_nothing(wallet_client, ledger):
    result = prepare(wallet_client)
    tampered = {**result["tx"], "amount": 9999}
    response = wallet_client.post("/api/transactions/submit", json={"tx": tampered, "signature": result["signature"]})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_SIGNATURE"
    assert ledger.records == []


def test_submit_rejects_corrupted_signature_and_records_nothing(wallet_client, ledger):
    result = prepare(wallet_client)
    response = wallet_client.post(
        "/api/transactions/submit", json={"tx": result["tx"], "signature": flip_byte(result["signature"])}
    )
    assert response.status_code == 400
    assert ledger.records == []


def test_submit_rejects_duplicate(wallet_client):
    result = prepare(wallet_client)
    body = {"tx": result["tx"], "signature": result["signature"]}
    assert wallet_client.post("/api/transactions/submit", json=body).status_code == 201
    second = wallet_client.post("/api/transactions/submit", json=body)
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "DUPLICATE_TRANSACTION"


def test_submit_rejects_transaction_from_another_sender(wallet_client, ledger):
    result = prepare(wallet_client)
    forged = {**result["tx"], "from": "qg" + "d" * 40}
    response = wallet_client.post("/api/transactions/submit", json={"tx": forged, "signature": result["signature"]})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "SENDER_MISMATCH"
    assert ledger.records == []


def test_submit_rejects_other_chain(wallet_client, ledger):
    result = prepare(wallet_client)
    # Re-signing is impossible without the key, so a changed chainId must fail signature checks first.
    other_chain = {**result["tx"], "chainId": 1}
    response = wallet_client.post("/api/transactions/submit", json={"tx": other_chain, "signature": result["signature"]})
    assert response.status_code == 400
    assert ledger.records == []


def test_submit_when_chain_is_down_returns_503(wallet_client, ledger):
    result = prepare(wallet_client)
    ledger.available = False
    response = wallet_client.post("/api/transactions/submit", json={"tx": result["tx"], "signature": result["signature"]})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "CHAIN_UNAVAILABLE"


# ---------- history and health ----------

def test_history_lists_newest_first(wallet_client):
    for amount in (10, 20):
        result = prepare(wallet_client, amount=amount)
        wallet_client.post("/api/transactions/submit", json={"tx": result["tx"], "signature": result["signature"]})
    history = wallet_client.get("/api/transactions").json()
    assert history["total"] == 2
    assert [item["amount"] for item in history["items"]] == [20, 10]


def test_history_rejects_bad_paging(wallet_client):
    assert wallet_client.get("/api/transactions?limit=0").status_code == 422


def test_health_reports_components(wallet_client):
    health = wallet_client.get("/api/health").json()
    assert health["status"] == "ok"
    assert health["mldsa"]["walletReady"] is True
    assert health["blockchain"]["connected"] is True
