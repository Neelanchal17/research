from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of sequential read-ahead with adaptive window sizing."""
    code: str  # C code implementing ra_init, ra_read, ra_hit_rate functions
