from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for FCFS disk scheduler implementation."""
    code: str  # C code implementing fcfs_init, fcfs_add_request, fcfs_process_all functions
