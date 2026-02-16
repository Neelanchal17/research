from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of lost write detection."""
    code: str  # C code implementing lwd_init, lwd_write_block, lwd_read_and_verify, lwd_simulate_lost_write, lwd_detect_lost_write functions
