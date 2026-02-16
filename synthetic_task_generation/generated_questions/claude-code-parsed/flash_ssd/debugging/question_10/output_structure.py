from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging over-provisioning management issue with slow power-on."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause
    code: str  # C code implementing op_init, get_op_ratio functions with proper capacity calculation
