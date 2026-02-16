from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a NUMA-aware I/O buffer allocator."""
    code: str  # C code implementing numa_init, numa_allocate, numa_free, numa_get_cross_node_allocations, numa_get_node_utilization, numa_get_node_for_address functions
