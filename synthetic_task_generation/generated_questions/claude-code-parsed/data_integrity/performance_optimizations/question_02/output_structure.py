from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of parallel disk scrubbing optimization."""
    code: str  # C code implementing init_scrub_controller, add_disk, get_next_batch, set_throttle, scrub_block functions
