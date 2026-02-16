from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for write coalescing for HDDs implementation."""
    code: str  # C code implementing coalescer_init, coalescer_write, coalescer_flush, coalescer_get_stats functions
