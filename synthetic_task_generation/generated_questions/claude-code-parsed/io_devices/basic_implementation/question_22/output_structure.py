from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a simple block device simulator."""
    code: str  # C code implementing blkdev_init, blkdev_destroy, blkdev_read_block, blkdev_write_block, blkdev_get_stats, blkdev_format, blkdev_get_capacity, blkdev_get_block_size functions
