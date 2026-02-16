from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a device polling mechanism."""
    code: str  # C code implementing poll_device_ready function
