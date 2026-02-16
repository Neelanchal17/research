from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext2-style bitmap hint optimization for track layout."""
    code: str  # C code implementing tl_init, tl_optimize_layout, tl_read_sequential, tl_delays_per_block functions
