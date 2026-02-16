from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of secure erase functionality."""
    code: str  # C code implementing se_init, se_destroy, se_secure_erase_block, se_secure_erase_range, se_full_sanitize, se_verify_sanitization functions
