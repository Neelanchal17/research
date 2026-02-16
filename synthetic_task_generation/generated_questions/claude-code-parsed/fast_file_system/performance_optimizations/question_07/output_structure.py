from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext2-style block group summary batching."""
    code: str  # C code implementing sm_init, sm_update, sm_flush, sm_writes_per_update functions
