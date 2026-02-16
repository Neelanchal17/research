from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of multi-stream write separation for reduced WAF."""
    code: str  # C code implementing ms_init, ms_destroy, ms_assign_stream, ms_write, ms_get_overall_wa functions
