from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Data values that produce different additive and XOR checksums, with explanation
