from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: (
        str  # Description of how to determine files/directories from file system state
    )
