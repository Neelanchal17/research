from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for SCAN (Elevator) disk scheduler implementation."""
    code: str  # C code implementing scan_init, scan_add_request, scan_process_all functions
