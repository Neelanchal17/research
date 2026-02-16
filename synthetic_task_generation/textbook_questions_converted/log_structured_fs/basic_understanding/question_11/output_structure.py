from pydantic import BaseModel


class Response_structure(BaseModel):
    visible_files: str  # Single letter: A, B, C, or D
    lost_creations: int  # Number of file creations lost
    foo_data_status: str  # Single letter: A, B, C, or D
    rollforward_purpose: str  # Single letter: A, B, C, or D
    frequent_checkpoint: str  # Single letter: A, B, C, or D
    infrequent_reason: str  # Single letter: A, B, C, or D
