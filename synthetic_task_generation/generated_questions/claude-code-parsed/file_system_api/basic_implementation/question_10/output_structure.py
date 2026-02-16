from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of symbolic link resolution."""
    code: str  # C code implementing symlink_init, symlink_create, symlink_read, symlink_remove, symlink_resolve, is_symlink functions
