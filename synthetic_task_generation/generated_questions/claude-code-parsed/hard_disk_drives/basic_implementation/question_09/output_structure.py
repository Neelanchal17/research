from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for LOOK disk scheduler implementation."""
    code: str  # C code implementing look_init, look_add_request, look_process_all functions
