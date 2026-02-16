from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext2-style fragment allocation for sub-block storage."""
    code: str  # C code implementing frag_init, frag_alloc, frag_free, frag_expand functions
