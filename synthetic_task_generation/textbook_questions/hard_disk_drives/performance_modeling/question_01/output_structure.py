from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: (
        str  # Detailed breakdown of seek, rotation, and transfer times for each request
    )
