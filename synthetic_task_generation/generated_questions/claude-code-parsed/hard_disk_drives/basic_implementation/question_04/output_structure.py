from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C-SCAN disk scheduler implementation."""
    code: str  # C code implementing cscan_init, cscan_add_request, cscan_process_all functions
