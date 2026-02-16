from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of an I/O scheduler for mixed latency and throughput workloads."""
    code: str  # C code implementing scheduler_init, scheduler_submit, scheduler_get_next, scheduler_complete, scheduler_get_latency_stats, scheduler_get_throughput functions
