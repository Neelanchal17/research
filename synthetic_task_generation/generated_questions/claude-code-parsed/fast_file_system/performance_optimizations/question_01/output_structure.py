from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext2-style block group locality allocator."""
    code: str  # C code implementing cga_init, cga_alloc_block, cga_avg_seek_distance functions
