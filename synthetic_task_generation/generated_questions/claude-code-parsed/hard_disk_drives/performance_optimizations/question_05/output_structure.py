from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for deadline I/O scheduler implementation."""
    code: str  # C code implementing deadline_init, deadline_add_request, deadline_get_next, deadline_get_stats functions
