from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of atomic rename operation with cycle detection."""
    code: str  # C code implementing rename_manager_init, create_file, lookup, rename_file, list_directory, delete_file, is_directory_empty, get_parent, is_ancestor, get_pending_operations, and recover_operation functions
