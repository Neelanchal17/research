from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of disk scrubber."""
    code: str  # C code implementing scrubber_init, scrubber_scrub_block, scrubber_scrub_range, scrubber_get_report functions
