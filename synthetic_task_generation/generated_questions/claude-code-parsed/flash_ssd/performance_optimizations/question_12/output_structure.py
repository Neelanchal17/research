from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of read disturb mitigation with proactive block refresh."""
    code: str  # C code implementing rdm_init, rdm_destroy, rdm_record_read, rdm_needs_refresh, rdm_refresh_block, rdm_check_all_blocks, rdm_get_read_count functions
