from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of file system link operations functions."""
    code: str  # C code implementing link_table_init, link_create_inode, link_add, link_remove, link_count, link_should_delete functions
