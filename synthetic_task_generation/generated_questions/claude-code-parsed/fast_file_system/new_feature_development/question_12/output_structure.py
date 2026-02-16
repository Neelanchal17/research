from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext4 inline data for small files."""
    code: str  # C code implementing ext4_inline_is_candidate, ext4_inline_create, ext4_inline_read, ext4_inline_write, ext4_inline_promote functions
