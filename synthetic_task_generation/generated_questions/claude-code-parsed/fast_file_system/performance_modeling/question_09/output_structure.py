from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for the response to the calculation question."""
    answer: str  # The space saved in KB by FFS inline symlink storage
