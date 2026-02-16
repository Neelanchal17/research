from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for the response to the calculation question."""
    answer: str  # The average intra-CG seek time in milliseconds
