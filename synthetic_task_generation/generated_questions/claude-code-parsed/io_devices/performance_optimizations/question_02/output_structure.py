from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of an adaptive interrupt coalescing algorithm."""
    code: str  # C code implementing coalescer_init, coalescer_event_arrived, coalescer_get_interrupt_rate, coalescer_get_avg_latency, coalescer_get_avg_batch_size functions
