from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of NVMe namespace management."""
    code: str  # C code implementing nsm_init, nsm_destroy, nsm_create, nsm_delete, nsm_write, nsm_read, nsm_list functions
