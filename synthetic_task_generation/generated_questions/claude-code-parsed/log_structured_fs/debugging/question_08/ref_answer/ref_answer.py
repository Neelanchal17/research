#!/usr/bin/env python3
"""
Reference answer for: f2fs Cleaning Cost Formula Error
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Calculate cleaning benefit: higher = better candidate */
double calc_cleaning_benefit(struct segment_info *seg) {
    double u = seg->utilization;
    double age = seg->age;

    if (u >= 1.0) return 0.0;  /* Full segment, no benefit */

    /* FIX: Correct formula (was (1+u)*age/(1-u) which is inverted) */
    double benefit = (1.0 - u) * age / (1.0 + u);
    return benefit;
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)

if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")
