from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of hardware CRC acceleration optimization."""
    code: str  # C code implementing compute_crc32 function with optional hardware acceleration
