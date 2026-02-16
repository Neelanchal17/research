from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of hierarchical checksums using Merkle tree."""
    code: str  # C code implementing Merkle tree hash computation and verification functions
