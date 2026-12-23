"""Keeps the full signed transaction for every recorded digest.

The blockchain stores only 32-byte hashes of the ML-DSA public key and signature
(the full values are 1,952 and 3,309 bytes). Keeping the originals here lets anyone
re-hash them, compare with the on-chain record and re-run ML-DSA verification.
"""

import json
import threading
from pathlib import Path


class SignatureArchive:
    def __init__(self, data_dir: Path):
        self.path = data_dir / "signed_transactions.jsonl"
        self._lock = threading.Lock()

    def save(self, digest: str, tx: dict, signature_b64: str, public_key_b64: str) -> None:
        entry = {"digest": digest, "tx": tx, "signature": signature_b64, "publicKey": public_key_b64}
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")

    def get(self, digest: str) -> dict | None:
        if not self.path.is_file():
            return None
        with self.path.open(encoding="utf-8") as handle:
            for line in handle:
                entry = json.loads(line)
                if entry["digest"] == digest:
                    return entry
        return None
