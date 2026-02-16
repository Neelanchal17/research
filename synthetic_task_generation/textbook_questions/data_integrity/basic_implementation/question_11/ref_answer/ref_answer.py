#!/usr/bin/env python3
"""
Reference answer for: Checksum Performance Comparison Answer Derivation: XOR is ~30-50% faster (1 op vs 4 ops per byte). Fletcher has better error detection (65025 vs 256 values). Both scale linearly with file size.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Performance comparison: Timing code using gettimeofday:
```c
#include <sys/time.h>
struct timeval start, end;
gettimeofday(&start, NULL);
// ... computation ...
gettimeofday(&end, NULL);
double elapsed = (end.tv_sec - start.tv_sec) + (end.tv_usec - start.tv_usec) / 1000000.0;
``` Results:
- XOR is ~30-50% faster (1 operation per byte)
- Fletcher has 4 operations per byte (2 adds, 2 mods)
- Both scale linearly with file size Recommendations:
- Use XOR for maximum speed with simple error detection
- Use Fletcher for better error detection (detects reordering)
- Fletcher usually preferred: overhead small vs I/O, better detection"""


if __name__ == "__main__":
    print(get_reference_answer())
