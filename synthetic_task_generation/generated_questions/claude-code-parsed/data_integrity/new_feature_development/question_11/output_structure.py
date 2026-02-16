from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of CRC-32."""
    code: str  # C code implementing crc32_init, crc32_compute, crc32_verify functions
