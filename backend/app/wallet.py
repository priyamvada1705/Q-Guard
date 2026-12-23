"""Stores the demo wallet's ML-DSA key pair on the backend's disk.

The secret key never leaves this module: API responses are built from
`Wallet.public_info()`, which has no secret fields.
"""

import json
import os
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from app.crypto import mldsa
from app.crypto.canonical import address_from_public_key, sha256, to_hex32

PUBLIC_KEY_FILE = "mldsa65_public.key"
SECRET_KEY_FILE = "mldsa65_secret.key"
META_FILE = "wallet.json"


@dataclass(frozen=True)
class Wallet:
    public_key: bytes
    secret_key: bytes
    address: str
    created_at: str

    def public_info(self) -> dict:
        return {
            "address": self.address,
            "algorithm": mldsa.ALGORITHM,
            "publicKeyHash": to_hex32(sha256(self.public_key)),
            "publicKeySize": len(self.public_key),
            "createdAt": self.created_at,
        }


class WalletExistsError(Exception):
    pass


class WalletStore:
    def __init__(self, key_dir: Path):
        self.key_dir = key_dir
        self._lock = threading.Lock()

    def exists(self) -> bool:
        return all((self.key_dir / name).is_file() for name in (PUBLIC_KEY_FILE, SECRET_KEY_FILE, META_FILE))

    def load(self) -> Wallet | None:
        if not self.exists():
            return None
        public_key = (self.key_dir / PUBLIC_KEY_FILE).read_bytes()
        secret_key = (self.key_dir / SECRET_KEY_FILE).read_bytes()
        meta = json.loads((self.key_dir / META_FILE).read_text(encoding="utf-8"))
        return Wallet(
            public_key=public_key,
            secret_key=secret_key,
            address=address_from_public_key(public_key),
            created_at=meta["createdAt"],
        )

    def generate(self, overwrite: bool = False) -> Wallet:
        with self._lock:
            if self.exists() and not overwrite:
                raise WalletExistsError()
            keys = mldsa.generate_keypair()
            created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
            self.key_dir.mkdir(parents=True, exist_ok=True)
            _write_private(self.key_dir / SECRET_KEY_FILE, keys.secret_key)
            (self.key_dir / PUBLIC_KEY_FILE).write_bytes(keys.public_key)
            meta = {
                "algorithm": mldsa.ALGORITHM,
                "address": address_from_public_key(keys.public_key),
                "createdAt": created_at,
            }
            (self.key_dir / META_FILE).write_text(json.dumps(meta, indent=2), encoding="utf-8")
            return Wallet(keys.public_key, keys.secret_key, meta["address"], created_at)


def _write_private(path: Path, data: bytes) -> None:
    """Create the file readable by the owner only (honoured on Linux/macOS; Windows uses folder ACLs)."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0), 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)
