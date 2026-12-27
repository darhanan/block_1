"""Own signature library. It imports the hash from Assignment 1 and the RSA from Task 1."""

from .signature import sign, verify

__all__ = ["sign", "verify"]
