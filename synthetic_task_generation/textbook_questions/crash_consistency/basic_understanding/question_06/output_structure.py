from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Description of name corruption and what information to trust
