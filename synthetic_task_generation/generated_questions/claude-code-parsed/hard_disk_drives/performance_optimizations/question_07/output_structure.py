from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for multi-queue I/O scheduler implementation."""
    code: str  # C code implementing mq_init, mq_add_request, mq_get_next_request, mq_get_requests_served, mq_get_avg_latency functions
