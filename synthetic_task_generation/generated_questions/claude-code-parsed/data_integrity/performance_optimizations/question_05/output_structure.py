from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of incremental checksum updates optimization."""
    code: str  # C code implementing compute_full_checksum, update_checksum_incremental, update_checksum_range functions
