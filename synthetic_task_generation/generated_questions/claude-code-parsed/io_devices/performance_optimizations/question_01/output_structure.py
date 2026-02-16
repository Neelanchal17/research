from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of an adaptive polling strategy."""
    code: str  # C code implementing poller_init, poller_wait_ready, poller_get_efficiency, poller_get_interval functions
