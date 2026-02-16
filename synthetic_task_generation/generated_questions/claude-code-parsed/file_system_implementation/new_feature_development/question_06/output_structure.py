from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of file locking support functions."""
    code: str  # C code implementing lock_init, lock_acquire, lock_release, lock_check, lock_count_holders functions
