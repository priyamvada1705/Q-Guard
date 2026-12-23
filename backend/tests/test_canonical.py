import re

from app.crypto.canonical import address_from_public_key, canonical_bytes, transaction_digest

TX = {"version": 1, "chainId": 31337, "from": "qg" + "a" * 40, "to": "qg" + "b" * 40,
      "amount": 250, "nonce": "0" * 32, "timestamp": 1767427200}


def test_field_order_does_not_change_bytes_or_digest():
    reordered = dict(reversed(list(TX.items())))
    assert canonical_bytes(reordered) == canonical_bytes(TX)
    assert transaction_digest(reordered) == transaction_digest(TX)


def test_canonical_form_is_compact_sorted_json():
    assert canonical_bytes({"b": 1, "a": "x"}) == b'{"a":"x","b":1}'


def test_any_field_change_changes_the_digest():
    for field, value in [("amount", 251), ("to", "qg" + "c" * 40), ("nonce", "1" * 32)]:
        assert transaction_digest({**TX, field: value}) != transaction_digest(TX)


def test_digest_is_bytes32_hex():
    assert re.fullmatch(r"0x[0-9a-f]{64}", transaction_digest(TX))


def test_address_format_and_determinism():
    address = address_from_public_key(b"\x01" * 1952)
    assert re.fullmatch(r"qg[0-9a-f]{40}", address)
    assert address == address_from_public_key(b"\x01" * 1952)
    assert address != address_from_public_key(b"\x02" * 1952)
