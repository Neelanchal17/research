from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging FTL mapping persistence issue after power loss."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause
    code: str  # C code implementing ftl_write, ftl_init, simulate_power_loss, recover_from_log functions with proper mapping persistence
