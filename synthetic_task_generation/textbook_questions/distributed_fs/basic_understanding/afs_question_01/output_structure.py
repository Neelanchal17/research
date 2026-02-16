from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Explanation of how to predict read values in AFS based on caching and callbacks
