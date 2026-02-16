from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of end-to-end data protection with checksums."""
    code: str  # C code implementing ps_init, ps_destroy, ps_write, ps_read, ps_inject_corruption, ps_get_stats functions
