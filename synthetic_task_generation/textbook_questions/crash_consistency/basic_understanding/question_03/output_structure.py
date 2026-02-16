from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: (
        str  # Description of orphan inode inconsistency and differences between cases
    )
