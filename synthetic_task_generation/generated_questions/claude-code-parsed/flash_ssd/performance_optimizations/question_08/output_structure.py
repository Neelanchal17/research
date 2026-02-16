from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of TRIM command batching with timeout-based flushing."""
    code: str  # C code implementing tbuf_init, tbuf_destroy, tbuf_submit, tbuf_process, tbuf_get_efficiency, tbuf_get_avg_latency functions
