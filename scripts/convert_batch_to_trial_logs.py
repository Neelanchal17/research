#!/usr/bin/env python3
"""
Convert batch results (Claude/OpenAI) to trial log format and save to question directories.
"""

import os
import json
from pathlib import Path
from datetime import datetime

# Updated paths for your environment
BASE_DIR = Path(__file__).parent.parent
MODEL_LOGS_BASE = BASE_DIR / "model_logs"
BATCH_OUTPUTS = MODEL_LOGS_BASE / "batch_outputs"
SELECTED_QUESTIONS = BASE_DIR / "scripts" / "selected_questions.json"

# Timestamp for this run
RUN_TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

def load_selected_questions():
    with open(SELECTED_QUESTIONS) as f:
        return json.load(f)["questions"]

def load_batch_results(filepath: Path, id_to_path: dict) -> dict:
    """Load batch results into a dict keyed by question path."""
    results = {}
    with open(filepath) as f:
        for line in f:
            if not line.strip():
                continue
            data = json.loads(line)
            custom_id = data.get("custom_id", "")
            question_path = id_to_path.get(custom_id, "")
            results[question_path] = data
    return results

def extract_claude_response(data: dict) -> tuple:
    """Extract response data from Claude batch result."""
    result = data.get("result", {})
    message = result.get("message", {})
    content = message.get("content", [])
    usage = message.get("usage", {})  # Usage is under message, not result

    input_tokens = usage.get("input_tokens", 0)
    output_tokens = usage.get("output_tokens", 0)

    # Extract structured response from tool_use
    response_data = None
    for block in content:
        if block.get("type") == "tool_use" and block.get("name") == "submit_response":
            response_data = block.get("input", {})
            break

    if response_data is None:
        # Fallback to text
        for block in content:
            if block.get("type") == "text":
                response_data = {"text": block.get("text", "")}
                break

    return response_data, input_tokens, output_tokens

def extract_openai_response(data: dict) -> tuple:
    """Extract response data from OpenAI batch result."""
    response = data.get("response", {})
    body = response.get("body", {})
    usage = body.get("usage", {})
    choices = body.get("choices", [])

    input_tokens = usage.get("prompt_tokens", 0)
    output_tokens = usage.get("completion_tokens", 0)

    response_data = None
    if choices:
        content = choices[0].get("message", {}).get("content", "")
        try:
            response_data = json.loads(content)
        except json.JSONDecodeError:
            response_data = {"text": content}

    return response_data, input_tokens, output_tokens

def load_evaluation_result(question_path: str, model_name: str) -> dict:
    """Load evaluation result from evaluation_comparison.json or re-evaluate."""
    # We'll use pre-computed scores from the evaluation
    eval_file = BATCH_OUTPUTS / "evaluation_comparison.json"
    with open(eval_file) as f:
        eval_data = json.load(f)

    # Get score from by_topic or by_question_type (approximate)
    # For accurate per-question scores, we need to re-run evaluation
    return None  # Will be filled in by running evaluation

def save_trial_log(question_path: str, model_name: str, response_data: dict,
                   input_tokens: int, output_tokens: int, score: float,
                   passed: bool, evaluation_result: dict):
    """Save trial log in the standard format."""
    logs_dir = MODEL_LOGS_BASE / question_path / "logs" / RUN_TIMESTAMP
    logs_dir.mkdir(parents=True, exist_ok=True)

    log_entry = {
        "trial": 0,
        "timestamp": datetime.now().isoformat(),
        "model": model_name,
        "run_timestamp": RUN_TIMESTAMP,
        "question_path": question_path,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "llm_response": response_data,
        "score": score,
        "passed": passed,
        "evaluation_result": evaluation_result,
        "error": None,
        "error_traceback": None
    }

    # Model name for filename
    filename_model = model_name.replace("-", "_").replace(".", "_")
    log_file = logs_dir / f"trial_0_{filename_model}.json"

    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_file

def main():
    print("=" * 60)
    print("Converting Batch Results to Trial Logs")
    print("=" * 60)
    print(f"Run timestamp: {RUN_TIMESTAMP}")

    # Load selected questions
    questions = load_selected_questions()
    print(f"Total questions: {len(questions)}")

    # Create id_to_path mapping
    id_to_path = {}
    for q_path in questions:
        custom_id = q_path.replace("/", "_")
        id_to_path[custom_id] = q_path

    # Load batch results
    print("\nLoading batch results...")
    claude_results = load_batch_results(BATCH_OUTPUTS / "claude_results.jsonl", id_to_path)
    openai_results = load_batch_results(BATCH_OUTPUTS / "openai_results.jsonl", id_to_path)
    print(f"  Claude results: {len(claude_results)}")
    print(f"  OpenAI results: {len(openai_results)}")

    # Load evaluation module for scoring
    import sys
    import importlib.util

    QUESTIONS_BASE = BASE_DIR / "synthetic_task_generation/generated_questions/claude-code-parsed"

    def load_modules(question_path):
        eval_path = QUESTIONS_BASE / question_path / "evaluate.py"
        struct_path = QUESTIONS_BASE / question_path / "output_structure.py"

        if not eval_path.exists() or not struct_path.exists():
            return None, None

        spec = importlib.util.spec_from_file_location("output_structure", struct_path)
        struct_module = importlib.util.module_from_spec(spec)
        sys.modules["output_structure"] = struct_module
        spec.loader.exec_module(struct_module)

        spec = importlib.util.spec_from_file_location("evaluate", eval_path)
        eval_module = importlib.util.module_from_spec(spec)
        sys.modules["evaluate"] = eval_module
        spec.loader.exec_module(eval_module)

        return eval_module, struct_module

    def evaluate_response(question_path, response_data, eval_module, struct_module):
        try:
            Response_structure = struct_module.Response_structure
            fields = set(Response_structure.model_fields.keys())

            kwargs = {}
            for field in fields:
                if field in response_data:
                    kwargs[field] = response_data[field]
                else:
                    # Default values
                    field_type = Response_structure.model_fields[field].annotation
                    if field_type == float:
                        kwargs[field] = 0.0
                    else:
                        kwargs[field] = ""

            response_obj = Response_structure(**kwargs)
            passed, details, score, _ = eval_module.evaluate_llm_response(response_obj)
            return score, passed, details
        except Exception as e:
            return 0.0, False, {"error": str(e)}

    # Process Claude results
    print("\n" + "-" * 60)
    print("Processing Claude Opus 4.5 results...")
    print("-" * 60)

    claude_logs = []
    for i, q_path in enumerate(questions):
        if (i + 1) % 50 == 0:
            print(f"  Processing {i+1}/{len(questions)}...")

        if q_path not in claude_results:
            continue

        data = claude_results[q_path]
        response_data, input_tokens, output_tokens = extract_claude_response(data)

        if response_data:
            eval_module, struct_module = load_modules(q_path)
            if eval_module and struct_module:
                score, passed, eval_result = evaluate_response(q_path, response_data, eval_module, struct_module)
            else:
                score, passed, eval_result = 0.0, False, {"error": "Could not load evaluation module"}

            log_file = save_trial_log(
                q_path, "claude-opus-4.5", response_data,
                input_tokens, output_tokens, score, passed, eval_result
            )
            claude_logs.append(log_file)

    print(f"  Saved {len(claude_logs)} Claude trial logs")

    # Process OpenAI results
    print("\n" + "-" * 60)
    print("Processing GPT-5.2 results...")
    print("-" * 60)

    openai_logs = []
    for i, q_path in enumerate(questions):
        if (i + 1) % 50 == 0:
            print(f"  Processing {i+1}/{len(questions)}...")

        if q_path not in openai_results:
            continue

        data = openai_results[q_path]
        response_data, input_tokens, output_tokens = extract_openai_response(data)

        if response_data:
            eval_module, struct_module = load_modules(q_path)
            if eval_module and struct_module:
                score, passed, eval_result = evaluate_response(q_path, response_data, eval_module, struct_module)
            else:
                score, passed, eval_result = 0.0, False, {"error": "Could not load evaluation module"}

            log_file = save_trial_log(
                q_path, "gpt-5.2", response_data,
                input_tokens, output_tokens, score, passed, eval_result
            )
            openai_logs.append(log_file)

    print(f"  Saved {len(openai_logs)} GPT-5.2 trial logs")

    print("\n" + "=" * 60)
    print("Done!")
    print(f"Logs saved to: {MODEL_LOGS_BASE}/*/logs/{RUN_TIMESTAMP}/")
    print("=" * 60)

if __name__ == "__main__":
    main()
