"""Transaction workflow: prepare (validate + sign) -> verify -> submit (re-verify + record)."""

from fastapi import APIRouter, Query, Request

from app.chain.ledger import ChainRejectedError, ChainUnavailableError
from app.crypto import mldsa
from app.crypto.canonical import sha256, to_hex32
from app.errors import ApiError
from app.schemas import PrepareRequest, SignedTransactionRequest, VerifyRequest
from app.transactions import (
    build_transaction,
    decode_b64,
    encode_b64,
    sign_transaction,
    verify_transaction,
)

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


def _require_wallet(request: Request):
    wallet = request.app.state.wallets.load()
    if wallet is None:
        raise ApiError(404, "NO_WALLET", "No wallet yet. Generate an ML-DSA key pair first.")
    return wallet


def _chain_unavailable(exc: Exception) -> ApiError:
    return ApiError(503, "CHAIN_UNAVAILABLE", str(exc))


@router.post("/prepare")
def prepare(body: PrepareRequest, request: Request) -> dict:
    wallet = _require_wallet(request)
    if body.to == wallet.address:
        raise ApiError(422, "VALIDATION_ERROR", "to: Receiver must be different from your own address.")
    try:
        chain_id = request.app.state.ledger.chain_id()
    except ChainUnavailableError as exc:
        raise _chain_unavailable(exc)

    tx = build_transaction(wallet.address, body.to, body.amount, chain_id)
    signature = encode_b64(sign_transaction(wallet, tx))
    check = verify_transaction(tx, signature, wallet.public_key)  # self-check before handing it out
    return {
        "tx": tx,
        "digest": check.digest,
        "signature": signature,
        "signatureSize": mldsa.SIGNATURE_SIZE,
        "publicKey": encode_b64(wallet.public_key),
        "publicKeySize": len(wallet.public_key),
        "algorithm": mldsa.ALGORITHM,
        "verified": check.valid,
    }


@router.post("/verify")
def verify(body: VerifyRequest, request: Request) -> dict:
    if body.publicKey is not None:
        public_key = decode_b64(body.publicKey)
        if public_key is None:
            raise ApiError(422, "VALIDATION_ERROR", "publicKey: Not valid base64.")
    else:
        public_key = _require_wallet(request).public_key
    check = verify_transaction(body.tx.as_dict(), body.signature, public_key)
    return {"valid": check.valid, "digest": check.digest, "reason": check.reason, "algorithm": mldsa.ALGORITHM}


@router.post("/submit", status_code=201)
def submit(body: SignedTransactionRequest, request: Request) -> dict:
    """Never trusts the client: re-verifies the ML-DSA signature before anything is recorded."""
    wallet = _require_wallet(request)
    ledger = request.app.state.ledger
    tx = body.tx.as_dict()

    if tx["from"] != wallet.address:
        raise ApiError(400, "SENDER_MISMATCH", "Transaction sender is not this wallet's address.")
    if tx["to"] == tx["from"]:
        raise ApiError(400, "INVALID_TRANSACTION", "Receiver must be different from the sender.")

    check = verify_transaction(tx, body.signature, wallet.public_key)
    if not check.valid:
        raise ApiError(400, "INVALID_SIGNATURE", check.reason, {"digest": check.digest})

    try:
        if tx["chainId"] != ledger.chain_id():
            raise ApiError(400, "CHAIN_MISMATCH", "Transaction was signed for a different chain.")
        if ledger.is_recorded(check.digest):
            raise ApiError(409, "DUPLICATE_TRANSACTION", "This transaction is already recorded.")
        signature = decode_b64(body.signature)
        receipt = ledger.record(
            digest=check.digest,
            sender=tx["from"],
            receiver=tx["to"],
            amount=tx["amount"],
            public_key_hash=to_hex32(sha256(wallet.public_key)),
            signature_hash=to_hex32(sha256(signature)),
            algorithm=mldsa.ALGORITHM,
        )
    except ChainUnavailableError as exc:
        raise _chain_unavailable(exc)
    except ChainRejectedError as exc:
        raise ApiError(409, "CHAIN_REJECTED", exc.reason)

    request.app.state.archive.save(check.digest, tx, body.signature, encode_b64(wallet.public_key))
    return {"digest": check.digest, "verified": True, "algorithm": mldsa.ALGORITHM, **receipt}


@router.get("")
def history(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict:
    try:
        return request.app.state.ledger.history(limit=limit, offset=offset)
    except ChainUnavailableError as exc:
        raise _chain_unavailable(exc)
