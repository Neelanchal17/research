#!/usr/bin/env python3
"""
Evaluation script for: Starvation and BSATF
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for understanding starvation and BSATF. """
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for starvation scenario description
    if re.search(r'(starv|indefinite|wait.*forever|never.*servic)', response_lower) and \
        re.search(r'(new|arriv|continu)', response_lower):
        score += 1.0 # Check for BSATF solution understanding
    if re.search(r'(bsatf|bound|window).*(complet|finish|servic)', response_lower) or \
        re.search(r'(window|batch).*(before|must)', response_lower):
        score += 1.0 # Check for trade-off understanding
    if re.search(r'(trade.?off|balance|fairness.*perform|perform.*fairness)', response_lower):
        score += 1.0 # Check for window size discussion or aging concept
    if re.search(r'(small|large).*window', response_lower) or \
        re.search(r'(aging|priority|increas.*wait)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ SATF can cause starvation when new requests keep arriving at better positions. BSATF solves this by requiring all requests in the current window to complete before examining new requests. This bounds the waiting time. Trade-off: Smaller windows favor fairness, larger windows favor performance. Aging is another solution that increases priority of waiting requests. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
