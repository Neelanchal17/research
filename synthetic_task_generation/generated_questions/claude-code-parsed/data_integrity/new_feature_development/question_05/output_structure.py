from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of block integrity checker."""
    code: str  # C code implementing block integrity checking with configurable checksums
