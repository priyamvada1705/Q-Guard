"""ML-DSA-65 (NIST FIPS 204) key generation, signing and verification.

All other backend code goes through these functions, so the underlying library
(currently pqcrypto) can be swapped without touching the API layer.
"""

from dataclasses import dataclass

from pqcrypto.sign import ml_dsa_65

ALGORITHM = "ML-DSA-65"
PUBLIC_KEY_SIZE = ml_dsa_65.PUBLIC_KEY_SIZE  # 1952 bytes
SECRET_KEY_SIZE = ml_dsa_65.SECRET_KEY_SIZE  # 4032 bytes
SIGNATURE_SIZE = ml_dsa_65.SIGNATURE_SIZE  # 3309 bytes

# FIPS 204 context string: binds every signature to this application and format
# version, so a Q-Guard signature cannot be replayed as a signature for another app.
CONTEXT = b"Q-Guard-tx-v1"


@dataclass(frozen=True)
class KeyPair:
    public_key: bytes
    secret_key: bytes


def generate_keypair() -> KeyPair:
    public_key, secret_key = ml_dsa_65.keygen()
    return KeyPair(public_key=public_key, secret_key=secret_key)


def sign(secret_key: bytes, message: bytes) -> bytes:
    return ml_dsa_65.sign(secret_key, message, context=CONTEXT)


def verify(public_key: bytes, message: bytes, signature: bytes) -> bool:
    """Return True only for a valid signature; never raises for bad input."""
    if len(public_key) != PUBLIC_KEY_SIZE or len(signature) != SIGNATURE_SIZE:
        return False
    try:
        ml_dsa_65.verify(public_key, message, signature, context=CONTEXT)
    except ValueError:  # pqcrypto.InvalidSignatureError subclasses ValueError
        return False
    return True
