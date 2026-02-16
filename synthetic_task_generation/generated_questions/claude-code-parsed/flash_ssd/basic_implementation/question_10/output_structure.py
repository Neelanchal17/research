from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of an over-provisioning manager."""
    code: str  # C code implementing op_manager_init, op_manager_destroy, op_manager_allocate_user_block, op_manager_return_block, op_manager_get_free_user_blocks, op_manager_get_user_blocks, op_manager_get_reserved_blocks functions
