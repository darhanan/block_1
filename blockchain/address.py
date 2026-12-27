"""An account address is the full public key as text: e:n in hexadecimal."""

from rsa_scratch import KEY_BITS, PUBLIC_EXPONENT


def key_to_address(public_key):
    n, e = public_key
    return f"{e:x}:{n:x}"


def address_to_key(address):
    """Return the public key. A text that is not a correct address gives a ValueError."""
    e, n = (int(part, 16) for part in address.split(":"))
    if key_to_address((n, e)) != address or e != PUBLIC_EXPONENT or n.bit_length() != KEY_BITS:
        raise ValueError("this is not a correct address")
    return n, e


def short_address(address):
    """The first and the last digits of n, only for the console."""
    n = address.split(":")[-1]
    return f"{n[:4]}…{n[-4:]}"
