from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Analysis of what client 1 reads for each specified schedule
