from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of an I/O scheduler with deadline (EDF) scheduling."""
    code: str  # C code implementing deadline_init, deadline_submit, deadline_get_next, deadline_complete, deadline_get_miss_rate, deadline_get_slack_histogram functions
