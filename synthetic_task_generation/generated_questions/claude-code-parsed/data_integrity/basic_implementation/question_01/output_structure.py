from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of XOR checksum algorithm."""
    code: str  # C code implementing the xor_checksum function
