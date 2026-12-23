"""Canonical transaction encoding, digests and Q-Guard addresses.

Signing and verification must see byte-for-byte identical input. Canonical JSON
(sorted keys, no whitespace, UTF-8) guarantees that the same transaction always
produces the same bytes, whatever order the fields arrive in.
"""

import hashlib
import json

ADDRESS_PREFIX = "qg"


def canonical_bytes(tx: dict) -> bytes:
    return json.dumps(tx, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def to_hex32(data: bytes) -> str:
    """Format a 32-byte hash the way Solidity bytes32 values are written: 0x + 64 hex."""
    return "0x" + data.hex()


def transaction_digest(tx: dict) -> str:
    return to_hex32(sha256(canonical_bytes(tx)))


def address_from_public_key(public_key: bytes) -> str:
    """A Q-Guard address is derived from the ML-DSA public key, not from an Ethereum key."""
    return ADDRESS_PREFIX + hashlib.sha256(public_key).hexdigest()[:40]
