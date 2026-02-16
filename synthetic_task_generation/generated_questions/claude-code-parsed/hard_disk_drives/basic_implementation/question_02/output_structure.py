from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for SSTF disk scheduler implementation."""
    code: str  # C code implementing sstf_init, sstf_add_request, sstf_process_all functions
