from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing LFS write throttling based on free space."""
    code: str  # C code implementing throttle_init, throttle_update_free, throttle_should_delay, throttle_get_delay, throttle_is_blocked, throttle_get_level functions
