from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of incremental checksum update."""
    code: str  # C code implementing inc_cs_init, inc_cs_compute_full, inc_cs_compute_incremental, inc_cs_verify_incremental functions
