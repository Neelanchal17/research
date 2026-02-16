from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a simple block device abstraction."""
    code: str  # C code implementing bdev_init, bdev_destroy, bdev_read_block, bdev_write_block, bdev_get_capacity, bdev_get_block_size, bdev_get_num_blocks, bdev_flush functions
