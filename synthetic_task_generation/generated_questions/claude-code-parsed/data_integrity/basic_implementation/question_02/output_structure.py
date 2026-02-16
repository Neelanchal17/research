from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of Fletcher-16 checksum algorithm."""
    code: str  # C code implementing the fletcher16 function
