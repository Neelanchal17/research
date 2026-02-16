from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of extended attributes support functions."""
    code: str  # C code implementing xattr_init, xattr_set, xattr_get, xattr_remove, xattr_list functions
