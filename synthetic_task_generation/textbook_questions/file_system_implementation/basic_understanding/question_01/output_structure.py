from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Description of how to identify each operation type from state changes
