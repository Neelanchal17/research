from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Analysis of possible read values and count of interleavings for each outcome
