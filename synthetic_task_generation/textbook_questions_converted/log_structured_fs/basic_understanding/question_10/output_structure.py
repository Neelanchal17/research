from pydantic import BaseModel


class Response_structure(BaseModel):
    sequential_imap_chunks: int  # Imap chunks needed for sequential allocation
    random_imap_chunks: int  # Imap chunks needed for random allocation
    sequential_cr_entries: int  # Non-null checkpoint region entries for sequential
    random_cr_entries: int  # Non-null checkpoint region entries for random
    better_locality: str  # Single letter: A, B, C, or D
    true_statement: str  # Single letter: A, B, C, or D
