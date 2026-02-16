from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Analysis of filespan with different L values
