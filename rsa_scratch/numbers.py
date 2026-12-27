"""Number theory for RSA, written from scratch.

Python integers are used only for + - * // % and bit operations.
pow(a, b, m), math.gcd and ready prime checks are not used.
"""

import random

# The operating system is the source of these random numbers, so they cannot be repeated from a seed.
RANDOM = random.SystemRandom()

SMALL_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97]


def power_mod(base, exponent, modulus):
    """base ** exponent % modulus by square and multiply: one step for each bit of the exponent."""
    result = 1 % modulus
    base %= modulus
    while exponent > 0:
        if exponent & 1:
            result = result * base % modulus
        base = base * base % modulus
        exponent >>= 1
    return result


def greatest_common_divisor(a, b):
    """The Euclidean algorithm."""
    while b:
        a, b = b, a % b
    return a


def inverse_mod(number, modulus):
    """Return x with number * x % modulus == 1 (the extended Euclidean algorithm)."""
    old_rest, rest = number % modulus, modulus
    old_x, x = 1, 0
    while rest:
        quotient = old_rest // rest
        old_rest, rest = rest, old_rest - quotient * rest
        old_x, x = x, old_x - quotient * x
    if old_rest != 1:
        raise ValueError("the inverse does not exist")
    return old_x % modulus


def is_probable_prime(number, rounds=40):
    """Miller-Rabin check. One round accepts a composite number with a chance of at most 1/4."""
    if number < 2:
        return False
    for prime in SMALL_PRIMES:
        if number % prime == 0:
            return number == prime
    # number - 1 = odd * 2 ** twos
    odd, twos = number - 1, 0
    while odd % 2 == 0:
        odd //= 2
        twos += 1
    for _ in range(rounds):
        x = power_mod(RANDOM.randrange(2, number - 1), odd, number)
        if x in (1, number - 1):
            continue
        for _ in range(twos - 1):
            x = x * x % number
            if x == number - 1:
                break
        else:
            return False  # this base proves that the number is composite
    return True


def random_prime(bits):
    """Return a random prime. The two highest bits are 1, so p * q has exactly 2 * bits bits."""
    while True:
        candidate = RANDOM.getrandbits(bits) | (0b11 << (bits - 2)) | 1
        if is_probable_prime(candidate):
            return candidate
