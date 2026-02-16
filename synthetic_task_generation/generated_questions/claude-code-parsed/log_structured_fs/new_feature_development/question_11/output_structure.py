from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing LFS configurable cleaning policy selection."""
    code: str  # C code implementing policy_init, policy_set_segment, policy_calc_score, policy_select, policy_set_policy, policy_get_policy functions
