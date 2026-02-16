from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of adaptive over-provisioning based on workload characteristics."""
    code: str  # C code implementing aop_init, aop_destroy, aop_observe_workload, aop_adjust, aop_get_current, aop_get_effective_wa functions
