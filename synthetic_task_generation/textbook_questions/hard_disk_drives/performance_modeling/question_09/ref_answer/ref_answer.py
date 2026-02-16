#!/usr/bin/env python3
"""
Reference answer for: Starvation and BSATF Answer Derivation: SATF can starve requests at unfavorable positions when new, better requests keep arriving. BSATF bounds starvation by requiring all requests in current window to complete before examining new requests. Trade-off: Performance vs fairness/predictability.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Creating starvation with SATF:
- Request at bad location (e.g., inner track, block 30)
- Stream of new requests at good locations (outer track)
- SATF always picks better-positioned new requests
- Original request starves With BSATF (-p BSATF -w 4):
- Must complete current window before examining new requests
- Starvation bounded by window size
- Guaranteed service within window Performance comparison:
- SATF: Best throughput, potential starvation
- BSATF: Slightly lower throughput, bounded waiting
- Smaller window: Better fairness, worse performance
- Larger window: Better performance, longer worst-case wait Trade-off considerations:
1. Real-time: Use smaller windows
2. Throughput: Use larger windows
3. Aging: Increase priority over time (combines both)"""


if __name__ == "__main__":
    print(get_reference_answer())
