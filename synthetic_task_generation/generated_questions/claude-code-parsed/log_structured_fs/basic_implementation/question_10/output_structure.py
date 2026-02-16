from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing LFS GC efficiency calculator."""
    code: str  # C code implementing eff_init, eff_write_cost, eff_cleaning_overhead, eff_bandwidth, eff_segment_time_ms, eff_optimal_utilization functions
