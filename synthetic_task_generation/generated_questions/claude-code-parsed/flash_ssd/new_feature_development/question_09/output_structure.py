from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of read disturb monitoring and mitigation."""
    code: str  # C code implementing rdm_init, rdm_destroy, rdm_record_read, rdm_needs_refresh, rdm_perform_refresh, rdm_get_read_count functions
