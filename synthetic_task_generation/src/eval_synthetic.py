#!/usr/bin/env python3
"""
Evaluation script for synthetic storage system benchmark questions.

This script evaluates LLM responses to benchmark questions in the new folder structure:
    question_XX/
    ├── input.txt           # Question body (task + code + background)
    ├── metadata.json       # Type, Difficulty, Topics, Expected Answer
    ├── evaluation/
    │   └── evaluation.py   # evaluate(response: str) -> dict
    ├── ref_answer/
    │   └── ref_answer.py   # Reference answer script
    ├── output_structure.py # (optional) Pydantic model for structured response
    └── contributor.txt     # Contributors

Usage:
    python eval_synthetic.py --task_path /path/to/question_XX --model gpt-4o
    python eval_synthetic.py --task_dir /path/to/topic/category --model gpt-4o --k 3
"""

import argparse
import sys
import os
import base64
import json
from typing import List, Optional
import importlib.util
import time

# Try to import optional dependencies
try:
    from openai import OpenAI
    from dotenv import load_dotenv
    import instructor
    from pydantic import BaseModel
    HAS_LLM_DEPS = True
except ImportError:
    HAS_LLM_DEPS = False
    print("Warning: LLM dependencies not found. Only local evaluation mode available.")


def load_dotenv_if_available():
    """Load environment variables if dotenv is available."""
    if HAS_LLM_DEPS:
        from dotenv import load_dotenv
        load_dotenv()


def initialize_client(model: str):
    """Initialize the appropriate client based on the model name."""
    if not HAS_LLM_DEPS:
        raise RuntimeError("LLM dependencies not installed. Install with: pip install openai instructor python-dotenv pydantic")

    openai_api_key = os.getenv("OPENAI_API_KEY")
    anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")

    if model.startswith(("gpt-", "o1", "o3", "o4")):
        if not openai_api_key:
            raise ValueError("OPENAI_API_KEY is not set. Check your .env file.")
        if model in ["o1", "o3", "o4-mini"]:
            return instructor.from_openai(OpenAI(api_key=openai_api_key), mode=instructor.Mode.JSON_O1)
        else:
            return instructor.from_openai(OpenAI(api_key=openai_api_key))

    elif model.startswith("claude-"):
        if not anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is not set. Check your .env file.")
        try:
            from anthropic import Anthropic
            return instructor.from_anthropic(Anthropic(api_key=anthropic_api_key), mode=instructor.Mode.ANTHROPIC_JSON)
        except ImportError:
            raise ImportError("anthropic module not found. Please install it with: pip install anthropic")

    else:
        raise ValueError(f"Unsupported model: {model}")


def load_input(task_path: str) -> str:
    """Load the question input from input.txt."""
    input_path = os.path.join(task_path, "input.txt")
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"input.txt not found at {input_path}")

    with open(input_path, "r") as f:
        return f.read().strip()


def load_metadata(task_path: str) -> dict:
    """Load metadata from metadata.json."""
    metadata_path = os.path.join(task_path, "metadata.json")
    if not os.path.exists(metadata_path):
        return {}

    with open(metadata_path, "r") as f:
        return json.load(f)


def load_evaluator(task_path: str):
    """Load the evaluation function from evaluation/evaluation.py."""
    eval_path = os.path.join(task_path, "evaluation", "evaluation.py")
    if not os.path.exists(eval_path):
        raise FileNotFoundError(f"evaluation.py not found at {eval_path}")

    # Add evaluation directory to path for local imports
    eval_dir = os.path.dirname(eval_path)
    sys.path.insert(0, eval_dir)

    try:
        spec = importlib.util.spec_from_file_location("evaluation", eval_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Look for evaluate function
        if hasattr(module, "evaluate"):
            return module.evaluate
        elif hasattr(module, "evaluate_llm_response"):
            return module.evaluate_llm_response
        else:
            raise AttributeError("evaluation.py must define an 'evaluate' function")
    finally:
        sys.path.pop(0)


def load_output_structure(task_path: str):
    """Load the output structure from output_structure.py if it exists."""
    structure_path = os.path.join(task_path, "output_structure.py")
    if not os.path.exists(structure_path):
        return None

    spec = importlib.util.spec_from_file_location("output_structure", structure_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Response_structure


def get_reference_answer(task_path: str) -> str:
    """Get the reference answer by running ref_answer/ref_answer.py."""
    ref_path = os.path.join(task_path, "ref_answer", "ref_answer.py")
    if not os.path.exists(ref_path):
        return None

    import subprocess
    result = subprocess.run(
        [sys.executable, ref_path],
        capture_output=True,
        text=True,
        cwd=os.path.join(task_path, "ref_answer")
    )
    return result.stdout.strip()


def collect_image_paths(task_path: str) -> List[str]:
    """Collect image paths from images/ folder if it exists."""
    images_dir = os.path.join(task_path, "images")
    if not os.path.isdir(images_dir):
        return []

    image_files = [
        os.path.join(images_dir, f)
        for f in os.listdir(images_dir)
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp"))
    ]
    return sorted(image_files)


def encode_image_to_base64(image_path: str) -> str:
    """Encode an image file to base64."""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def query_llm(prompt: str, model: str, image_paths: Optional[List[str]] = None,
              response_structure=None) -> tuple:
    """Query the LLM and return (response, completion_tokens)."""
    if not HAS_LLM_DEPS:
        raise RuntimeError("LLM dependencies not installed")

    client = initialize_client(model)

    # Build messages
    if image_paths:
        content = [{"type": "text", "text": prompt}]
        for img_path in image_paths:
            ext = img_path.split('.')[-1].lower()
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/{ext};base64,{encode_image_to_base64(img_path)}"
                }
            })
        messages = [{"role": "user", "content": content}]
    else:
        messages = [{"role": "user", "content": prompt}]

    # Make API call
    kwargs = {
        "model": model,
        "messages": messages,
    }

    if response_structure:
        kwargs["response_model"] = response_structure

    if model == "gpt-4o":
        kwargs["temperature"] = 0.0
        kwargs["max_tokens"] = 4096

    if model.startswith("claude-"):
        kwargs["max_tokens"] = 4096
        response = client.messages.create(**kwargs)
        # Get token count
        try:
            if hasattr(response, '_raw_response'):
                completion_tokens = response._raw_response.usage.output_tokens
            else:
                completion_tokens = 0
        except:
            completion_tokens = 0
    else:
        response = client.chat.completions.create(**kwargs)
        # Get token count
        try:
            if hasattr(response, '_raw_response'):
                completion_tokens = response._raw_response.usage.completion_tokens
            else:
                completion_tokens = 0
        except:
            completion_tokens = 0

    return response, completion_tokens


def evaluate_response(task_path: str, response: str) -> dict:
    """Evaluate a response using the task's evaluation function."""
    evaluate_fn = load_evaluator(task_path)
    result = evaluate_fn(response)

    # Normalize result format
    if isinstance(result, dict):
        return result
    elif isinstance(result, (int, float)):
        return {"score": float(result)}
    elif isinstance(result, tuple):
        # Handle (passed, details, score, _) format
        return {"score": result[2] if len(result) > 2 else (1.0 if result[0] else 0.0)}
    else:
        return {"score": 0.0}


def run_task(task_path: str, model: str = None, response: str = None,
             k: int = 1, delay: int = 3) -> List[dict]:
    """
    Run evaluation on a task.

    If response is provided, evaluate it directly.
    If model is provided, query LLM k times and evaluate each response.
    """
    results = []

    # Load task components
    prompt = load_input(task_path)
    metadata = load_metadata(task_path)

    print(f"Task: {os.path.basename(task_path)}")
    print(f"  Type: {metadata.get('type', 'unknown')}")
    print(f"  Difficulty: {metadata.get('difficulty', 'unknown')}")

    if response:
        # Direct evaluation mode
        print("  Mode: Direct evaluation")
        result = evaluate_response(task_path, response)
        result["response"] = response
        results.append(result)
        print(f"  Score: {result.get('score', 0)}")

    elif model:
        # LLM query mode
        print(f"  Mode: LLM query ({model})")

        output_structure = load_output_structure(task_path)
        image_paths = collect_image_paths(task_path)

        for i in range(k):
            if i > 0:
                print(f"  Waiting {delay}s before next query...")
                time.sleep(delay)

            print(f"  Trial {i+1}/{k}...")
            try:
                llm_response, tokens = query_llm(
                    prompt, model, image_paths, output_structure
                )

                # Convert response to string for evaluation
                if hasattr(llm_response, 'model_dump_json'):
                    response_str = llm_response.model_dump_json()
                elif hasattr(llm_response, '__str__'):
                    response_str = str(llm_response)
                else:
                    response_str = str(llm_response)

                result = evaluate_response(task_path, response_str)
                result["response"] = response_str
                result["completion_tokens"] = tokens
                result["trial"] = i + 1

            except Exception as e:
                print(f"  Error: {e}")
                result = {"score": 0.0, "error": str(e), "trial": i + 1}

            results.append(result)
            print(f"  Trial {i+1} score: {result.get('score', 0)}")

    else:
        # Just show reference answer
        ref_answer = get_reference_answer(task_path)
        if ref_answer:
            print(f"  Reference answer: {ref_answer}")
        result = {"reference_answer": ref_answer}
        results.append(result)

    return results


def run_task_directory(task_dir: str, model: str = None, k: int = 1,
                       delay: int = 3, log_dir: str = None) -> dict:
    """Run evaluation on all tasks in a directory."""
    all_results = {}

    # Find all question folders
    question_folders = []
    for item in sorted(os.listdir(task_dir)):
        item_path = os.path.join(task_dir, item)
        if os.path.isdir(item_path) and os.path.exists(os.path.join(item_path, "input.txt")):
            question_folders.append(item_path)

    print(f"Found {len(question_folders)} questions in {task_dir}")

    for task_path in question_folders:
        task_name = os.path.basename(task_path)
        print(f"\n{'='*60}")

        try:
            results = run_task(task_path, model=model, k=k, delay=delay)
            all_results[task_name] = results

            # Save log if log_dir specified
            if log_dir:
                log_path = os.path.join(log_dir, f"{task_name}_results.json")
                os.makedirs(log_dir, exist_ok=True)
                with open(log_path, "w") as f:
                    json.dump(results, f, indent=2)

        except Exception as e:
            print(f"  Error processing {task_name}: {e}")
            all_results[task_name] = [{"error": str(e)}]

    # Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")

    total_score = 0
    total_tasks = 0
    for task_name, results in all_results.items():
        if results and "score" in results[0]:
            avg_score = sum(r.get("score", 0) for r in results) / len(results)
            total_score += avg_score
            total_tasks += 1
            print(f"  {task_name}: {avg_score:.2f}")

    if total_tasks > 0:
        print(f"\nOverall average: {total_score/total_tasks:.2f}")

    return all_results


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate synthetic storage system benchmark questions"
    )
    parser.add_argument("--task_path", type=str,
                       help="Path to a single question folder")
    parser.add_argument("--task_dir", type=str,
                       help="Path to directory containing question folders")
    parser.add_argument("--model", type=str,
                       help="LLM model to use (e.g., gpt-4o, claude-3-opus)")
    parser.add_argument("--response", type=str,
                       help="Direct response to evaluate (for testing)")
    parser.add_argument("--k", type=int, default=1,
                       help="Number of trials per task (default: 1)")
    parser.add_argument("--delay", type=int, default=3,
                       help="Delay between API calls in seconds (default: 3)")
    parser.add_argument("--log_dir", type=str,
                       help="Directory to save evaluation logs")

    args = parser.parse_args()

    # Load environment variables
    load_dotenv_if_available()

    # Validate arguments
    if not args.task_path and not args.task_dir:
        parser.error("Must specify either --task_path or --task_dir")

    if args.task_path and args.task_dir:
        parser.error("Cannot specify both --task_path and --task_dir")

    # Run evaluation
    if args.task_path:
        if not os.path.isdir(args.task_path):
            print(f"Error: {args.task_path} is not a directory")
            return

        results = run_task(
            args.task_path,
            model=args.model,
            response=args.response,
            k=args.k,
            delay=args.delay
        )

        if args.log_dir:
            os.makedirs(args.log_dir, exist_ok=True)
            log_path = os.path.join(args.log_dir, f"{os.path.basename(args.task_path)}_results.json")
            with open(log_path, "w") as f:
                json.dump(results, f, indent=2)
            print(f"\nResults saved to {log_path}")

    else:
        if not os.path.isdir(args.task_dir):
            print(f"Error: {args.task_dir} is not a directory")
            return

        results = run_task_directory(
            args.task_dir,
            model=args.model,
            k=args.k,
            delay=args.delay,
            log_dir=args.log_dir
        )


if __name__ == "__main__":
    main()
