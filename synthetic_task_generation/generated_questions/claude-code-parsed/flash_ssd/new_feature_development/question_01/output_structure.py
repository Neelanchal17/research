from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of power loss protection for FTL mapping table."""
    code: str  # C code implementing psftl_init, psftl_destroy, psftl_write, psftl_checkpoint, psftl_simulate_power_loss, psftl_recover, psftl_get_mapping functions
