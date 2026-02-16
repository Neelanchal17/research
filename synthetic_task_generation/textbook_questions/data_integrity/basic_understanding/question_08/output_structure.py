from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Data values that produce Fletcher collision and explanation of when collisions occur
