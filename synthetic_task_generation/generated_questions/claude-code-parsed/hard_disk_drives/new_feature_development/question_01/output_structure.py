from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for I/O statistics tracking implementation."""
    code: str  # C code implementing disk_stats_init, disk_stats_submit_io, disk_stats_complete_io, disk_stats_get_stats, disk_stats_reset functions
