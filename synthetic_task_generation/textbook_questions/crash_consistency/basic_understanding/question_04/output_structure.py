from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: (
        str  # Description of orphan directory issues and detection/repair strategies
    )
