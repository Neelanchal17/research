from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of copy-checksum fusion optimization."""
    code: str  # C code implementing compute_checksum_only, copy_and_checksum, prefetch_next_block functions
