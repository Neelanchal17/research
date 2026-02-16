from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Description of the file allocation layout with L=30
