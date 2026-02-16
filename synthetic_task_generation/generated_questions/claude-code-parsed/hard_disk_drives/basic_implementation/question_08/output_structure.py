from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for disk bandwidth and IOPS calculator implementation."""
    code: str  # C code implementing bw_calc_init, bw_calc_sequential_bandwidth, bw_calc_random_bandwidth, bw_calc_iops functions
