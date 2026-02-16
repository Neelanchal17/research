from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of multi-channel I/O striping for SSD parallelism."""
    code: str  # C code implementing channel_init, channel_destroy, channel_get_for_page, channel_record_io, channel_find_least_busy, channel_get_utilization functions
