from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Data values that produce equal additive and XOR checksums, with explanation of when this occurs
