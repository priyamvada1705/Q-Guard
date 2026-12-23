from app.crypto import mldsa

MESSAGE = b'{"amount":250,"to":"qg..."}'


def test_key_and_signature_sizes_match_fips_204_ml_dsa_65():
    keys = mldsa.generate_keypair()
    assert len(keys.public_key) == 1952
    assert len(keys.secret_key) == 4032
    assert len(mldsa.sign(keys.secret_key, MESSAGE)) == 3309


def test_valid_signature_verifies():
    keys = mldsa.generate_keypair()
    signature = mldsa.sign(keys.secret_key, MESSAGE)
    assert mldsa.verify(keys.public_key, MESSAGE, signature) is True


def test_modified_message_is_rejected():
    keys = mldsa.generate_keypair()
    signature = mldsa.sign(keys.secret_key, MESSAGE)
    assert mldsa.verify(keys.public_key, MESSAGE.replace(b"250", b"999"), signature) is False


def test_corrupted_signature_is_rejected():
    keys = mldsa.generate_keypair()
    signature = bytearray(mldsa.sign(keys.secret_key, MESSAGE))
    signature[100] ^= 0x01
    assert mldsa.verify(keys.public_key, MESSAGE, bytes(signature)) is False


def test_signature_from_another_key_is_rejected():
    signer, other = mldsa.generate_keypair(), mldsa.generate_keypair()
    signature = mldsa.sign(signer.secret_key, MESSAGE)
    assert mldsa.verify(other.public_key, MESSAGE, signature) is False


def test_wrong_length_inputs_are_rejected_without_raising():
    keys = mldsa.generate_keypair()
    signature = mldsa.sign(keys.secret_key, MESSAGE)
    assert mldsa.verify(keys.public_key, MESSAGE, signature[:-1]) is False
    assert mldsa.verify(keys.public_key[:-1], MESSAGE, signature) is False


def test_signatures_are_bound_to_the_q_guard_context():
    from pqcrypto.sign import ml_dsa_65

    keys = mldsa.generate_keypair()
    no_context_signature = ml_dsa_65.sign(keys.secret_key, MESSAGE)
    assert mldsa.verify(keys.public_key, MESSAGE, no_context_signature) is False
