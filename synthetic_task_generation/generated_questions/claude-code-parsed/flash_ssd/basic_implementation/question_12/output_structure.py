from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a block-level mapping table."""
    code: str  # C code implementing bmt_init, bmt_destroy, bmt_allocate, bmt_lookup, bmt_invalidate, bmt_count_used functions
