from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a hybrid polling-interrupt strategy."""
    code: str  # C code implementing hybrid_init, hybrid_start_io, hybrid_wait_completion, hybrid_get_poll_ratio, hybrid_get_avg_latency, hybrid_get_cpu_efficiency functions
