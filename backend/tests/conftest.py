import pytest
from fastapi.testclient import TestClient

from app.chain.ledger import ChainUnavailableError
from app.config import Settings
from app.main import create_app


class FakeLedger:
    """In-memory stand-in for LedgerClient so API tests need no blockchain node."""

    def __init__(self):
        self.records = []
        self.available = True

    def _check(self):
        if not self.available:
            raise ChainUnavailableError("Blockchain node unavailable: test")

    def status(self):
        return {
            "connected": self.available,
            "chainId": 31337,
            "contractAddress": "0x" + "1" * 40,
            "recordCount": len(self.records),
            "recorderAuthorized": True,
            "error": None if self.available else "Blockchain node unavailable: test",
        }

    def chain_id(self):
        self._check()
        return 31337

    def is_recorded(self, digest):
        self._check()
        return any(r["digest"] == digest for r in self.records)

    def record(self, **fields):
        self._check()
        self.records.append(fields)
        record_id = len(self.records) - 1
        return {
            "recordId": record_id,
            "txHash": "0x" + f"{record_id:064x}",
            "blockNumber": record_id + 1,
            "gasUsed": 1,
            "contractAddress": "0x" + "1" * 40,
        }

    def history(self, limit=20, offset=0):
        self._check()
        items = [dict(r, recordId=i) for i, r in enumerate(self.records)][::-1]
        return {"items": items[offset : offset + limit], "total": len(items), "limit": limit, "offset": offset}


@pytest.fixture
def ledger():
    return FakeLedger()


@pytest.fixture
def client(tmp_path, ledger):
    settings = Settings(
        rpc_url="http://unused",
        recorder_private_key=None,
        deployment_file=tmp_path / "unused.json",
        key_dir=tmp_path / "keys",
        data_dir=tmp_path / "data",
        frontend_origin="http://localhost:5173",
    )
    return TestClient(create_app(settings, ledger=ledger))


@pytest.fixture
def wallet_client(client):
    assert client.post("/api/keys/generate").status_code == 201
    return client


RECEIVER = "qg" + "b" * 40
