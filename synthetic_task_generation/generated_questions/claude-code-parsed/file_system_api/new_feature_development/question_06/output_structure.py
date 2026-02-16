from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of disk quota management for users and groups."""
    code: str  # C code implementing quota_init, quota_set_limits, quota_check_alloc, quota_record_alloc, quota_record_free, quota_over_soft, quota_get_usage functions
