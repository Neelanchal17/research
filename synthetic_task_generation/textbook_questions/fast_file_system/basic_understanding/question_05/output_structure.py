from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Analysis of dirspan metrics for directories
