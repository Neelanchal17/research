from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext2-style fast bitmap search with hint tracking."""
    code: str  # C code implementing fb_init, fb_alloc, fb_free, fb_ops_per_alloc functions
