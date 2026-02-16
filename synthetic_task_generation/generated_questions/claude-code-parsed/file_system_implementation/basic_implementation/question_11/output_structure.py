from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of path resolution functions."""
    code: str  # C code implementing path_parse, path_get_component, path_depth, path_is_absolute, path_basename, path_dirname functions
