from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of fast symlink extension functions."""
    code: str  # C code implementing symlink_init, symlink_read functions
