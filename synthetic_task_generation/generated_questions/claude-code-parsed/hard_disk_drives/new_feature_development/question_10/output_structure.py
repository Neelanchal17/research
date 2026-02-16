from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for request merging and splitting implementation."""
    code: str  # C code implementing reqmgr_init, reqmgr_submit_request, reqmgr_get_pending_requests, reqmgr_get_merge_stats functions
