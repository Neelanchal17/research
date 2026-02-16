from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of symbolic link support functions."""
    code: str  # C code implementing symlink_init, symlink_create, symlink_resolve, symlink_is_link, symlink_readlink functions
