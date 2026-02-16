from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Latency distribution analysis including min, max, average, and distribution characteristics
