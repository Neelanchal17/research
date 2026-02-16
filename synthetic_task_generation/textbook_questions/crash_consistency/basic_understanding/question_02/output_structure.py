from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Description of the inconsistency and how to fix it
