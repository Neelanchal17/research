from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a TRIM command handler."""
    code: str  # C code implementing trim_handler_init, trim_handler_destroy, trim_handler_map_page, trim_handler_trim, trim_handler_trim_range, trim_handler_get_physical_page, trim_handler_is_trimmed, trim_handler_get_trimmed_count functions
