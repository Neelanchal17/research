from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Traffic matrix showing client distribution and whether traffic is balanced
