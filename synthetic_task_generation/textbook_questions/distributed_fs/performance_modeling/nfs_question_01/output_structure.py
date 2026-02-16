from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # The time period analysis including duration, date, and timestamp conversion
