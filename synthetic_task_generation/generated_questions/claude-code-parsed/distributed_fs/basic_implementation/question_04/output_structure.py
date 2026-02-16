from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of NFS READ/WRITE operations."""
    code: str  # C code implementing nfs_server_init, nfs_create, nfs_read, nfs_write, and nfs_getsize functions
