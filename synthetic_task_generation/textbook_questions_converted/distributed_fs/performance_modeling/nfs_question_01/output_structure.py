from pydantic import BaseModel


class Response_structure(BaseModel):
    duration_ms: int  # Duration of trace in milliseconds
    ops_per_second: int  # Operations per second
    year: int  # Year the trace was captured
