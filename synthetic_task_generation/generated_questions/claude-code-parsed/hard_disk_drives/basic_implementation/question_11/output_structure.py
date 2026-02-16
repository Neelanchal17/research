from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for disk request merger implementation."""
    code: str  # C code implementing merger_init, merger_add_request, merger_merge_requests, merger_get_stats functions
