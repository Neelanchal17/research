from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Explanation of file size field and sparse file behavior
