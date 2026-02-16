from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a write amplification tracker."""
    code: str  # C code implementing wa_tracker_init, wa_tracker_record_host_write, wa_tracker_record_gc_write, wa_tracker_record_flash_write, wa_tracker_get_write_amplification, wa_tracker_get_gc_overhead functions
