from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing LFS incremental checkpoint with dirty tracking."""
    code: str  # C code implementing icp_init, icp_update_inode, icp_checkpoint, icp_get_dirty_count, icp_get_checkpoint_count functions
