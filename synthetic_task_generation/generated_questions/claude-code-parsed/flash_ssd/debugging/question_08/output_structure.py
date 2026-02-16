from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging mapping table recovery issue after power loss."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause
    code: str  # C code implementing load_checkpoint, recover_mapping_table functions with proper page validation
