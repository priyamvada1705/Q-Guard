"""Builds, signs and verifies Q-Guard transactions."""

import base64
import binascii
import secrets
import time
from dataclasses import dataclass

from app.crypto import mldsa
from app.crypto.canonical import canonical_bytes, transaction_digest
from app.wallet import Wallet

TX_VERSION = 1


def build_transaction(sender: str, receiver: str, amount: int, chain_id: int) -> dict:
    return {
        "version": TX_VERSION,
        "chainId": chain_id,
        "from": sender,
        "to": receiver,
        "amount": amount,
        "nonce": secrets.token_hex(16),  # makes two identical payments distinct
        "timestamp": int(time.time()),
    }


def sign_transaction(wallet: Wallet, tx: dict) -> bytes:
    return mldsa.sign(wallet.secret_key, canonical_bytes(tx))


def encode_b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def decode_b64(value: str) -> bytes | None:
    try:
        return base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        return None


@dataclass(frozen=True)
class Verification:
    valid: bool
    digest: str
    reason: str


def verify_transaction(tx: dict, signature_b64: str, public_key: bytes) -> Verification:
    digest = transaction_digest(tx)
    signature = decode_b64(signature_b64)
    if signature is None:
        return Verification(False, digest, "Signature is not valid base64.")
    if len(signature) != mldsa.SIGNATURE_SIZE:
        return Verification(
            False, digest, f"Signature must be {mldsa.SIGNATURE_SIZE} bytes, got {len(signature)}."
        )
    if not mldsa.verify(public_key, canonical_bytes(tx), signature):
        return Verification(False, digest, "Signature does not match the transaction data.")
    return Verification(True, digest, "Signature is valid for this transaction and public key.")
