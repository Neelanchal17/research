from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of file permission checking."""
    code: str  # C code implementing check_access, get_owner_perms, get_group_perms, get_other_perms, is_owner, is_in_group functions
