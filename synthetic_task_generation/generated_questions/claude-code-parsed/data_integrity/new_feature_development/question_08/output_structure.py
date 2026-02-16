from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of cryptographic integrity for dm-integrity."""
    code: str  # C code implementing crypto_integrity_init, crypto_integrity_compute_hmac, crypto_integrity_verify_hmac, crypto_integrity_cleanup functions
