from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of inode structure management functions."""
    code: str  # C code implementing inode_init_file, inode_init_dir, inode_add_block, inode_get_block, inode_link, inode_unlink functions
