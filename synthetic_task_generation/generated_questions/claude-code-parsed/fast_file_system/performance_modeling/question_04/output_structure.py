from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for the response to the calculation question."""
    answer: str  # The number of seeks required for sequential write
