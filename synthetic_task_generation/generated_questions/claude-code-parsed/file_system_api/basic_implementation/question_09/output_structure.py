from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of file mode string parsing."""
    code: str  # C code implementing mode_to_string, string_to_mode, octal_to_mode, mode_to_octal, apply_chmod functions
