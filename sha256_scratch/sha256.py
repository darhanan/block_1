"""SHA-256 (FIPS 180-4) written from scratch, without any cryptographic library.

Only integers, lists, loops and the operators + & | ^ ~ << >> are used.
The main function is sha256_hex(data): text or bytes in, 64 hex digits out.
"""

MASK_32 = 0xFFFFFFFF

# First 32 bits of the fractional parts of the square roots of the first 8 primes.
INITIAL_STATE = [
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
]

# First 32 bits of the fractional parts of the cube roots of the first 64 primes.
ROUND_CONSTANTS = [
    0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5, 0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5,
    0xD807AA98, 0x12835B01, 0x243185BE, 0x550C7DC3, 0x72BE5D74, 0x80DEB1FE, 0x9BDC06A7, 0xC19BF174,
    0xE49B69C1, 0xEFBE4786, 0x0FC19DC6, 0x240CA1CC, 0x2DE92C6F, 0x4A7484AA, 0x5CB0A9DC, 0x76F988DA,
    0x983E5152, 0xA831C66D, 0xB00327C8, 0xBF597FC7, 0xC6E00BF3, 0xD5A79147, 0x06CA6351, 0x14292967,
    0x27B70A85, 0x2E1B2138, 0x4D2C6DFC, 0x53380D13, 0x650A7354, 0x766A0ABB, 0x81C2C92E, 0x92722C85,
    0xA2BFE8A1, 0xA81A664B, 0xC24B8B70, 0xC76C51A3, 0xD192E819, 0xD6990624, 0xF40E3585, 0x106AA070,
    0x19A4C116, 0x1E376C08, 0x2748774C, 0x34B0BCB5, 0x391C0CB3, 0x4ED8AA4A, 0x5B9CCA4F, 0x682E6FF3,
    0x748F82EE, 0x78A5636F, 0x84C87814, 0x8CC70208, 0x90BEFFFA, 0xA4506CEB, 0xBEF9A3F7, 0xC67178F2,
]


def rotate_right(value, count):
    """Rotate a 32-bit number: bits that fall off the right return on the left."""
    return ((value >> count) | (value << (32 - count))) & MASK_32


def pad_message(message):
    """Add bit 1, then zeros, then the length in bits, up to a multiple of 64 bytes."""
    bit_length = len(message) * 8
    padded = bytearray(message)
    padded.append(0x80)  # binary 1000 0000
    while len(padded) % 64 != 56:
        padded.append(0)
    for shift in range(56, -1, -8):  # length as 8 bytes, most significant byte first
        padded.append((bit_length >> shift) & 0xFF)
    return bytes(padded)


def expand_block(block):
    """Turn one 64-byte block into 64 words of 32 bits (the message schedule)."""
    words = []
    for i in range(0, 64, 4):
        words.append((block[i] << 24) | (block[i + 1] << 16) | (block[i + 2] << 8) | block[i + 3])
    for i in range(16, 64):
        w15 = words[i - 15]
        w2 = words[i - 2]
        sigma0 = rotate_right(w15, 7) ^ rotate_right(w15, 18) ^ (w15 >> 3)
        sigma1 = rotate_right(w2, 17) ^ rotate_right(w2, 19) ^ (w2 >> 10)
        words.append((words[i - 16] + sigma0 + words[i - 7] + sigma1) & MASK_32)
    return words


def compression_round(state, word, constant):
    """One of the 64 rounds: mix one word and one constant into the 8 registers."""
    a, b, c, d, e, f, g, h = state
    sum1 = rotate_right(e, 6) ^ rotate_right(e, 11) ^ rotate_right(e, 25)
    choice = (e & f) ^ (~e & g)  # e selects bits from f or from g
    temp1 = (h + sum1 + choice + constant + word) & MASK_32
    sum0 = rotate_right(a, 2) ^ rotate_right(a, 13) ^ rotate_right(a, 22)
    majority = (a & b) ^ (a & c) ^ (b & c)  # the bit that most of a, b, c have
    temp2 = (sum0 + majority) & MASK_32
    return [(temp1 + temp2) & MASK_32, a, b, c, (d + temp1) & MASK_32, e, f, g]


def sha256_hex(data):
    """Return the SHA-256 hash of text (as UTF-8) or bytes as 64 lowercase hex digits."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    message = pad_message(data)
    state = list(INITIAL_STATE)
    for start in range(0, len(message), 64):
        words = expand_block(message[start:start + 64])
        registers = state
        for i in range(64):
            registers = compression_round(registers, words[i], ROUND_CONSTANTS[i])
        # Adding the old state makes the block impossible to simply run backwards.
        state = [(old + new) & MASK_32 for old, new in zip(state, registers)]
    return "".join(f"{value:08x}" for value in state)


def count_different_bits(hex_a, hex_b):
    """Count the bits that differ between two hashes (used for the avalanche effect)."""
    difference = int(hex_a, 16) ^ int(hex_b, 16)
    count = 0
    while difference:
        count += difference & 1
        difference >>= 1
    return count
