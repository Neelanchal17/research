from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for disk I/O time calculator implementation."""
    code: str  # C code implementing disk_calc_init, disk_calc_rotational_latency, disk_calc_random_io_time, disk_calc_sequential_io_time functions
