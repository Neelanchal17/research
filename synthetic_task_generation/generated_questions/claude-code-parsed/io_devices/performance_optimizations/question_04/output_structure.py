from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of an I/O request merger."""
    code: str  # C code implementing merger_init, merger_submit, merger_flush, merger_get_merge_ratio, merger_get_avg_request_size functions
