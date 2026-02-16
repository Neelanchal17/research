from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of I/O QoS with bandwidth and IOPS limits."""
    code: str  # C code implementing qos_init, qos_destroy, qos_create_class, qos_assign_range, qos_submit_io, qos_is_within_limits functions
