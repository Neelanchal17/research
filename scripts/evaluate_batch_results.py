#!/usr/bin/env python3
"""
Evaluate batch results and compare with existing models.
"""

import os
import sys
import json
import importlib.util
from pathlib import Path
from collections import defaultdict

# Paths - Updated for your environment
BASE_DIR = Path(__file__).parent.parent
QUESTIONS_BASE = BASE_DIR / "synthetic_task_generation/generated_questions/claude-code-parsed"
MODEL_LOGS_BASE = BASE_DIR / "model_logs"
BATCH_OUTPUTS = MODEL_LOGS_BASE / "batch_outputs"
SELECTED_QUESTIONS = BASE_DIR / "scripts" / "selected_questions.json"

# Existing models to compare
EXISTING_MODELS = ["deepseek_v3_2", "qwen3_coder_480b", "gpt_oss_120b", "qwen3_thinker"]

def load_evaluate_module(question_path: str):
    """Load the evaluate.py module for a question."""
    eval_path = QUESTIONS_BASE / question_path / "evaluate.py"
    if not eval_path.exists():
        return None

    spec = importlib.util.spec_from_file_location("evaluate", eval_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["evaluate"] = module
    spec.loader.exec_module(module)
    return module

def load_output_structure(question_path: str):
    """Load the output_structure.py module for a question."""
    struct_path = QUESTIONS_BASE / question_path / "output_structure.py"
    if not struct_path.exists():
        return None

    spec = importlib.util.spec_from_file_location("output_structure", struct_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["output_structure"] = module
    spec.loader.exec_module(module)
    return module

def get_question_type(question_path: str) -> str:
    """Extract question type from path."""
    parts = question_path.split("/")
    if len(parts) >= 2:
        return parts[1]
    return "unknown"

def extract_response_content(text: str, question_type: str):
    """Extract response content based on question type."""
    import re

    if question_type == "basic_understanding":
        # MCQ - look for letter answer
        return text
    elif question_type == "performance_modeling":
        # Numerical - try to extract number
        # Look for final answer patterns with various number formats
        patterns = [
            r'\*\*(?:answer|maximum|total|result)[^*]*?=?\s*([0-9,]+(?:\.[0-9]+)?)\s*(?:IOPS|MB|GB|ms|s|seconds|%)?',
            r'(?:answer|maximum|total|result|final)[:\s=]+\**\s*([0-9,]+(?:\.[0-9]+)?)',
            r'=\s*\**([0-9,]+(?:\.[0-9]+)?)\s*(?:IOPS|MB|GB|ms|s|%)',
            r'([0-9,]+(?:\.[0-9]+)?)\s*(?:IOPS|MB/s|GB|ms|seconds)',
        ]
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                # Take the last match (usually the final answer)
                try:
                    val = matches[-1].replace(',', '')
                    return float(val)
                except:
                    pass

        # Try to find numbers with units anywhere
        number_pattern = r'([0-9,]+(?:\.[0-9]+)?)\s*(?:IOPS|MB|GB|ms|s|seconds|%|million|M\b)'
        matches = re.findall(number_pattern, text, re.IGNORECASE)
        if matches:
            try:
                val = matches[-1].replace(',', '')
                return float(val)
            except:
                pass

        # Fallback: find any number in the last part of the response
        last_section = text[-1000:] if len(text) > 1000 else text
        numbers = re.findall(r'([0-9,]+(?:\.[0-9]+)?)', last_section)
        if numbers:
            try:
                val = numbers[-1].replace(',', '')
                return float(val)
            except:
                pass
        return 0.0
    else:
        # Code-based questions
        return text

def extract_mcq_answer(text: str, search_early: bool = False) -> str:
    """Extract MCQ letter from response.

    Args:
        text: The response text
        search_early: If True, prefer earlier matches (for debugging where code comes at end)
                     If False, prefer later matches (for basic_understanding where answer is at end)
    """
    import re

    # If response is just a letter
    text_stripped = text.strip().upper()
    if text_stripped in ['A', 'B', 'C', 'D']:
        return text_stripped

    # Strong patterns indicating answer
    strong_patterns = [
        r'(?:the\s+)?(?:answer|root\s*cause)\s*(?:is)?[:\s]+\*?\*?\(?([A-D])\)?\*?\*?',
        r'\*\*([A-D])\*\*',
        r'(?:correct|right)\s+(?:answer|option)\s*(?:is)?[:\s]+([A-D])',
    ]

    for pattern in strong_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            # For debugging, take first match; for basic_understanding, take last
            return matches[0].upper() if search_early else matches[-1].upper()

    # Look for option patterns like "B)" or "B."
    option_patterns = [
        r'\b([A-D])\)',
        r'\b([A-D])\.',
    ]

    for pattern in option_patterns:
        matches = re.findall(pattern, text)
        if matches:
            return matches[0].upper() if search_early else matches[-1].upper()

    # Fallback: any standalone letter
    letter_matches = re.findall(r'\b([A-D])\b', text)
    if letter_matches:
        return letter_matches[0].upper() if search_early else letter_matches[-1].upper()

    return 'A'  # Default

def evaluate_response(question_path: str, response_data) -> dict:
    """Evaluate a single response.

    Args:
        question_path: Path to the question
        response_data: Either a dict (structured JSON response) or string (raw text response)
    """
    question_type = get_question_type(question_path)

    try:
        # Load modules
        eval_module = load_evaluate_module(question_path)
        struct_module = load_output_structure(question_path)

        if not eval_module or not struct_module:
            return {"error": "Could not load evaluation module", "score": 0.0}

        Response_structure = struct_module.Response_structure
        fields = set(Response_structure.__fields__.keys())

        # Get field types
        field_types = {}
        for fname, finfo in Response_structure.model_fields.items():
            field_types[fname] = finfo.annotation

        # Handle structured dict response (from tool calls / json_schema)
        if isinstance(response_data, dict):
            kwargs = {}
            for field in fields:
                if field in response_data:
                    value = response_data[field]
                    # Convert types if needed
                    if field_types.get(field) == float and isinstance(value, str):
                        try:
                            value = float(value.replace(',', ''))
                        except:
                            value = 0.0
                    kwargs[field] = value
                else:
                    # Field missing, use default
                    if field_types.get(field) == float:
                        kwargs[field] = 0.0
                    else:
                        kwargs[field] = ""
        else:
            # Handle unstructured text response (fallback)
            response_text = str(response_data)
            kwargs = {}

            if "answer" in fields and "code" in fields:
                # Debugging questions - need both MCQ answer and code
                kwargs["answer"] = extract_mcq_answer(response_text, search_early=True)
                kwargs["code"] = response_text
            elif "answer" in fields:
                answer_type = field_types.get("answer")
                if answer_type == float:
                    val = extract_response_content(response_text, "performance_modeling")
                    kwargs["answer"] = val
                elif answer_type == str:
                    if question_type == "basic_understanding":
                        kwargs["answer"] = extract_mcq_answer(response_text, search_early=False)
                    else:
                        kwargs["answer"] = response_text
                else:
                    kwargs["answer"] = response_text
            elif "code" in fields:
                kwargs["code"] = response_text

        response_obj = Response_structure(**kwargs)

        # Evaluate
        passed, details, score, _ = eval_module.evaluate_llm_response(response_obj)
        return {
            "passed": passed,
            "score": score,
            "details": details
        }
    except Exception as e:
        return {"error": str(e), "score": 0.0, "passed": False}

def load_batch_results(filepath: Path, id_to_path: dict, is_structured: bool = False) -> dict:
    """Load batch results into a dict keyed by question path.

    Args:
        filepath: Path to the results JSONL file
        id_to_path: Mapping from custom_id to question path
        is_structured: If True, extract structured JSON from tool calls/json_schema responses
    """
    results = {}
    with open(filepath) as f:
        for line in f:
            if not line.strip():
                continue
            data = json.loads(line)
            custom_id = data.get("custom_id", "")
            question_path = id_to_path.get(custom_id, "")

            response_data = None

            # Extract response
            if "result" in data:  # Claude format
                message = data["result"].get("message", {})
                content = message.get("content", [])

                if is_structured:
                    # Look for tool_use block with structured response
                    for block in content:
                        if block.get("type") == "tool_use" and block.get("name") == "submit_response":
                            response_data = block.get("input", {})
                            break

                if response_data is None:
                    # Fallback to text content
                    for block in content:
                        if block.get("type") == "text":
                            response_data = block.get("text", "")
                            break
                    if response_data is None:
                        response_data = ""

            elif "response" in data:  # OpenAI format
                body = data["response"].get("body", {})
                choices = body.get("choices", [])
                if choices:
                    content = choices[0].get("message", {}).get("content", "")
                    if is_structured and content:
                        # Parse JSON response
                        try:
                            response_data = json.loads(content)
                        except json.JSONDecodeError:
                            response_data = content
                    else:
                        response_data = content
                else:
                    response_data = ""
            else:
                response_data = ""

            results[question_path] = response_data
    return results

def load_existing_model_results(question_path: str, model_name: str) -> dict:
    """Load first trial result for an existing model."""
    # Find the logs directory
    logs_dir = MODEL_LOGS_BASE / question_path / "logs"
    if not logs_dir.exists():
        return None

    # Find trial_0 file for this model
    for run_dir in sorted(logs_dir.iterdir()):
        if run_dir.is_dir():
            trial_file = run_dir / f"trial_0_{model_name}.json"
            if trial_file.exists():
                with open(trial_file) as f:
                    return json.load(f)
    return None

def main():
    print("=" * 70)
    print("Batch Results Evaluation and Comparison")
    print("=" * 70)

    # Load selected questions
    with open(SELECTED_QUESTIONS) as f:
        selected = json.load(f)
    questions = selected["questions"]
    print(f"\nTotal questions: {len(questions)}")

    # Create mapping from custom_id to question path
    id_to_path = {}
    for q_path in questions:
        custom_id = q_path.replace("/", "_")
        id_to_path[custom_id] = q_path

    # Load batch results
    print("\nLoading batch results...")
    claude_results = load_batch_results(BATCH_OUTPUTS / "claude_results.jsonl", id_to_path, is_structured=True)
    openai_results = load_batch_results(BATCH_OUTPUTS / "openai_results.jsonl", id_to_path, is_structured=True)
    print(f"  Claude results: {len(claude_results)}")
    print(f"  OpenAI results: {len(openai_results)}")

    # Evaluate batch results
    print("\n" + "-" * 70)
    print("Evaluating batch results...")
    print("-" * 70)

    claude_scores = []
    openai_scores = []
    existing_scores = {model: [] for model in EXISTING_MODELS}

    scores_by_type = defaultdict(lambda: {"claude": [], "openai": [], **{m: [] for m in EXISTING_MODELS}})
    scores_by_topic = defaultdict(lambda: {"claude": [], "openai": [], **{m: [] for m in EXISTING_MODELS}})

    for i, q_path in enumerate(questions):
        if (i + 1) % 20 == 0:
            print(f"  Processing {i+1}/{len(questions)}...")

        question_type = get_question_type(q_path)
        topic = q_path.split("/")[0]

        # Evaluate Claude
        if q_path in claude_results:
            result = evaluate_response(q_path, claude_results[q_path])
            score = result.get("score", 0.0)
            claude_scores.append(score)
            scores_by_type[question_type]["claude"].append(score)
            scores_by_topic[topic]["claude"].append(score)

        # Evaluate OpenAI
        if q_path in openai_results:
            result = evaluate_response(q_path, openai_results[q_path])
            score = result.get("score", 0.0)
            openai_scores.append(score)
            scores_by_type[question_type]["openai"].append(score)
            scores_by_topic[topic]["openai"].append(score)

        # Load existing model results
        for model in EXISTING_MODELS:
            trial = load_existing_model_results(q_path, model)
            if trial:
                score = trial.get("score", 0.0)
                if score is None:
                    score = 0.0
                existing_scores[model].append(score)
                scores_by_type[question_type][model].append(score)
                scores_by_topic[topic][model].append(score)

    # Print overall results
    print("\n" + "=" * 70)
    print("OVERALL RESULTS")
    print("=" * 70)

    def avg(lst):
        return sum(lst) / len(lst) if lst else 0.0

    print(f"\n{'Model':<25} {'Questions':<12} {'Avg Score':<12} {'Pass Rate':<12}")
    print("-" * 61)
    print(f"{'Claude Opus 4.5':<25} {len(claude_scores):<12} {avg(claude_scores):.3f}        {sum(1 for s in claude_scores if s >= 0.5)/len(claude_scores)*100:.1f}%")
    print(f"{'GPT-5.2':<25} {len(openai_scores):<12} {avg(openai_scores):.3f}        {sum(1 for s in openai_scores if s >= 0.5)/len(openai_scores)*100:.1f}%")
    print("-" * 61)
    for model in EXISTING_MODELS:
        scores = existing_scores[model]
        if scores:
            model_display = model.replace("_", "-")
            print(f"{model_display:<25} {len(scores):<12} {avg(scores):.3f}        {sum(1 for s in scores if s >= 0.5)/len(scores)*100:.1f}%")

    # Print by question type
    print("\n" + "=" * 70)
    print("RESULTS BY QUESTION TYPE")
    print("=" * 70)

    type_order = ["basic_understanding", "basic_implementation", "debugging",
                  "performance_modeling", "performance_optimizations", "new_feature_development"]

    print(f"\n{'Question Type':<28} {'Claude':<10} {'GPT-5.2':<10}", end="")
    for model in EXISTING_MODELS:
        print(f" {model[:12]:<12}", end="")
    print()
    print("-" * 100)

    for qtype in type_order:
        if qtype in scores_by_type:
            data = scores_by_type[qtype]
            print(f"{qtype:<28} {avg(data['claude']):.3f}     {avg(data['openai']):.3f}    ", end="")
            for model in EXISTING_MODELS:
                print(f" {avg(data[model]):.3f}       ", end="")
            print()

    # Print by topic
    print("\n" + "=" * 70)
    print("RESULTS BY TOPIC")
    print("=" * 70)

    print(f"\n{'Topic':<28} {'Claude':<10} {'GPT-5.2':<10}", end="")
    for model in EXISTING_MODELS:
        print(f" {model[:12]:<12}", end="")
    print()
    print("-" * 100)

    for topic in sorted(scores_by_topic.keys()):
        data = scores_by_topic[topic]
        print(f"{topic:<28} {avg(data['claude']):.3f}     {avg(data['openai']):.3f}    ", end="")
        for model in EXISTING_MODELS:
            print(f" {avg(data[model]):.3f}       ", end="")
        print()

    # Save detailed results
    results_summary = {
        "overall": {
            "claude_opus_4.5": {"count": len(claude_scores), "avg_score": avg(claude_scores), "pass_rate": sum(1 for s in claude_scores if s >= 0.5)/len(claude_scores) if claude_scores else 0},
            "gpt_5.2": {"count": len(openai_scores), "avg_score": avg(openai_scores), "pass_rate": sum(1 for s in openai_scores if s >= 0.5)/len(openai_scores) if openai_scores else 0},
        },
        "by_question_type": {},
        "by_topic": {}
    }

    for model in EXISTING_MODELS:
        scores = existing_scores[model]
        if scores:
            results_summary["overall"][model] = {
                "count": len(scores),
                "avg_score": avg(scores),
                "pass_rate": sum(1 for s in scores if s >= 0.5)/len(scores)
            }

    for qtype, data in scores_by_type.items():
        results_summary["by_question_type"][qtype] = {
            "claude_opus_4.5": avg(data["claude"]),
            "gpt_5.2": avg(data["openai"]),
            **{model: avg(data[model]) for model in EXISTING_MODELS}
        }

    for topic, data in scores_by_topic.items():
        results_summary["by_topic"][topic] = {
            "claude_opus_4.5": avg(data["claude"]),
            "gpt_5.2": avg(data["openai"]),
            **{model: avg(data[model]) for model in EXISTING_MODELS}
        }

    output_file = BATCH_OUTPUTS / "evaluation_comparison.json"
    with open(output_file, 'w') as f:
        json.dump(results_summary, f, indent=2)
    print(f"\n\nDetailed results saved to: {output_file}")

if __name__ == "__main__":
    main()
