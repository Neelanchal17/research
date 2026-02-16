from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of batched TRIM processing for SSD efficiency."""
    code: str  # C code implementing trim_init, trim_destroy, trim_add, trim_flush, trim_get_efficiency functions
