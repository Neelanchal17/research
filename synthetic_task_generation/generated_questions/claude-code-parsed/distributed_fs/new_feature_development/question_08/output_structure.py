from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of per-client storage quota management."""
    code: str  # C code implementing quota_manager_init, set_quota, get_quota, get_usage, check_quota, allocate, release, is_over_quota, get_remaining_quota, is_grace_period_expired, and get_all_clients_over_quota functions
