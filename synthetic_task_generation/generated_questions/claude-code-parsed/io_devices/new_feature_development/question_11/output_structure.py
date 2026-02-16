from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of device capability discovery and query interface."""
    code: str  # C code implementing capmgr_init, capmgr_register_capability, capmgr_has_capability, capmgr_get_capability_params, capmgr_list_capabilities, capmgr_find_devices_with_capability functions
