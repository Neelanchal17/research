from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Checksum values for both data sets and explanation of how Fletcher detects reordering
