from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of automatic device queue depth tuning."""
    code: str  # C code implementing tuner_init, tuner_record_completion, tuner_get_recommended_qd, tuner_get_p99_latency functions
