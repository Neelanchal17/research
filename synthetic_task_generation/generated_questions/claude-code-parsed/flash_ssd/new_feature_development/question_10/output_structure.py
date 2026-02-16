from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of Zoned Namespace SSD interface."""
    code: str  # C code implementing zns_init, zns_destroy, zns_open_zone, zns_write, zns_reset_zone, zns_get_write_pointer, zns_get_state functions
