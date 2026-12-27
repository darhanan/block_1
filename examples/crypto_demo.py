"""Show RSA encryption and the three signature cases: python3 -m examples.crypto_demo"""

from rsa_scratch import apply_key, decrypt, encrypt, generate_keys, make_keys
from signature_scratch import sign, verify


def main():
    public, private = make_keys(61, 53, 17)
    print(f"Small example: public key {public}, private key {private}")
    print(f"  65 encrypts to {apply_key(65, public)}, 2790 decrypts to {apply_key(2790, private)}")

    public, private = generate_keys()
    other_public, other_private = generate_keys()
    message = "Hello from Alice"
    ciphertext = encrypt(message, public)
    print(f"\nNew key, n has {public[0].bit_length()} bits")
    print(f"  message     : {message}")
    print(f"  ciphertext  : {ciphertext[0]:x}")
    print(f"  correct key : {decrypt(ciphertext, private)}")
    try:
        print(f"  wrong key   : {decrypt(ciphertext, other_private)!r}")
    except ValueError as error:
        print(f"  wrong key   : error, {error}")

    signature = sign(message, private)
    print(f"\nSignature: {signature:x}")
    print(f"  valid signature  : {verify(message, signature, public)}")
    print(f"  changed message  : {verify(message + '!', signature, public)}")
    print(f"  wrong public key : {verify(message, signature, other_public)}")


if __name__ == "__main__":
    main()
