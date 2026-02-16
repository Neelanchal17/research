from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of access control lists functions."""
    code: str  # C code implementing acl_init, acl_add, acl_remove, acl_check, acl_get_perms functions
