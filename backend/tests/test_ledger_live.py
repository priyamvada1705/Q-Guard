"""Runs LedgerClient against a real Hardhat node.

Needs `npm run node` and `npm run deploy:local` in blockchain/; skipped otherwise.
"""

import secrets

import pytest

from app.chain.ledger import ChainRejectedError, LedgerClient
from app.config import load_settings

settings = load_settings()
HARDHAT_ACCOUNT_0 = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"


@pytest.fixture(scope="module")
def live_ledger():
    ledger = LedgerClient(
        settings.rpc_url, settings.deployment_file, settings.recorder_private_key or HARDHAT_ACCOUNT_0
    )
    status = ledger.status()
    if not status["connected"] or status["error"]:
        pytest.skip(f"No usable local chain: {status['error'] or 'node not running'}")
    return ledger


def random_hash() -> str:
    return "0x" + secrets.token_hex(32)


def test_record_then_read_back_from_events(live_ledger):
    digest = random_hash()
    receipt = live_ledger.record(digest, "qg" + "a" * 40, "qg" + "b" * 40, 42, random_hash(), random_hash())
    assert receipt["txHash"].startswith("0x") and len(receipt["txHash"]) == 66
    assert live_ledger.is_recorded(digest) is True

    items = live_ledger.history(limit=100)["items"]
    match = next(item for item in items if item["digest"] == digest)
    assert match["txHash"] == receipt["txHash"]
    assert match["recordId"] == receipt["recordId"]
    assert match["amount"] == 42 and match["algorithm"] == "ML-DSA-65"


def test_duplicate_digest_is_rejected_by_the_contract(live_ledger):
    digest = random_hash()
    live_ledger.record(digest, "qg" + "a" * 40, "qg" + "b" * 40, 1, random_hash(), random_hash())
    with pytest.raises(ChainRejectedError, match="DuplicateDigest"):
        live_ledger.record(digest, "qg" + "a" * 40, "qg" + "b" * 40, 1, random_hash(), random_hash())
