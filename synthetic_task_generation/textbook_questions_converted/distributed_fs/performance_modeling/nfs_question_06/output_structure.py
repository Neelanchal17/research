from pydantic import BaseModel


class Response_structure(BaseModel):
    avg_getattr_ms: float  # Average GETATTR latency in milliseconds
    max_write_ms: float  # Maximum WRITE latency in milliseconds
    overall_avg_ms: float  # Overall average latency in milliseconds
