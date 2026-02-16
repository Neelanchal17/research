from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for the response to the calculation question."""
    answer: str  # The time savings in milliseconds from rotational delay optimization
