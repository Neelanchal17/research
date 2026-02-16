from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for SPTF (Shortest Positioning Time First) scheduler implementation."""
    code: str  # C code implementing sptf_init, sptf_add_request, sptf_calculate_positioning_time, sptf_get_next, sptf_process_all functions
