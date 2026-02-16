from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of addition-based checksum algorithm."""
    code: str  # C code implementing the addition_checksum function
