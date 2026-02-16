from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for disk benchmark suite implementation."""
    code: str  # C code implementing bench_init, bench_run_sequential_read, bench_run_random_read, bench_run_full_suite, bench_generate_report functions
