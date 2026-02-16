#!/usr/bin/env python3
"""
Generate per-question evaluation JSON for Storage System Design Benchmark.
Uses LLM to evaluate questions based on technical soundness, clearness, depth, and overall quality.
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional, List
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from openai import OpenAI
import instructor
import time

# Load environment variables
load_dotenv()

# Initialize API keys
openai_api_key = os.getenv("OPENAI_API_KEY")
anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")


class QuestionEvaluation(BaseModel):
    """Structure for LLM evaluation response."""
    technical_soundness: int = Field(
        ...,
        ge=1,
        le=3,
        description="1=Complete hallucination, 2=Contains factual errors, 3=No issue"
    )
    technical_soundness_explanation: str = Field(
        ...,
        description="Brief explanation for the technical soundness score"
    )
    clearness: int = Field(
        ...,
        ge=1,
        le=4,
        description="1=Don't know what this is talking about, 2=Idea there but logic unclear, 3=Mostly clear, 4=Very clear"
    )
    clearness_explanation: str = Field(
        ...,
        description="Brief explanation for the clearness score"
    )
    technical_depth: int = Field(
        ...,
        ge=1,
        le=5,
        description="1=Trivial/beginner, 2=Shallow/some familiarity needed, 3=Moderate/solid working knowledge, 4=Deep/expert-level, 5=Very Deep/advanced cross-domain"
    )
    technical_depth_explanation: str = Field(
        ...,
        description="Brief explanation for the technical depth score"
    )
    overall_quality: int = Field(
        ...,
        ge=1,
        le=5,
        description="1=Reject, 2=Major revision, 3=Minor revision, 4=Accept as is, 5=Best question candidate"
    )
    overall_quality_explanation: str = Field(
        ...,
        description="Brief explanation for the overall quality score"
    )


EVALUATION_PROMPT = """You are an expert evaluator of technical questions about storage systems.
Evaluate the following question based on these criteria:

## Technical Soundness (1-3)
Assess whether the question is technically accurate and free from errors. Check if the concepts, APIs, and implementation details are correct.
- 1: Complete hallucination - The question contains completely fabricated or nonsensical technical content
- 2: Contains factual errors - The question has some technical inaccuracies but shows understanding of the domain
- 3: No issue - The question is technically accurate and free from errors

## Clearness (1-4)
Evaluate how clearly the question is written. Consider if the task, requirements, and expected behavior are easy to understand.
- 1: Don't know what this is talking about - Completely incomprehensible
- 2: Idea there, but logic unclear - The general topic is identifiable but the question/task is confusing
- 3: Mostly clear - The question is understandable with minor ambiguities
- 4: Very clear - The question is perfectly clear, well-structured, and unambiguous

## Technical Depth (1-5)
Assess the level of technical complexity and sophistication required to answer the question. Consider the depth of domain knowledge, reasoning complexity, and skill level needed.
- 1: Trivial - Basic recall; beginner-level knowledge sufficient
- 2: Shallow - Some familiarity with the topic needed
- 3: Moderate - Solid working knowledge required
- 4: Deep - Expert-level or multi-step reasoning required
- 5: Very Deep - Advanced concepts or cross-domain mastery needed

## Overall Quality (1-5)
Rate the overall quality and readiness of the question. Consider all aspects: technical accuracy, clarity, completeness, and whether it's ready for use.
- 1: Reject - Major issues, not usable
- 2: Major revision - Significant problems need to be fixed
- 3: Minor revision - Small improvements needed
- 4: Accept as is - Good quality, ready for use
- 5: Best question candidate - Excellent quality, exemplary question

---

## Question to Evaluate:

{question_content}

---

Provide your evaluation with scores and brief explanations (2-3 sentences each) for each criterion.
"""


def initialize_client(model: str):
    """Initialize the appropriate client based on the model name."""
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
        raise ValueError(f"Unsupported model: {model}. Use gpt-4o, gpt-4o-mini, or claude-* models.")


def query_llm(client, prompt: str, model: str, response_structure: BaseModel):
    """Query the LLM for evaluation."""
    try:
        if model.startswith(("gpt-", "o1", "o3", "o4")):
            kwargs = {
                "model": model,
                "response_model": response_structure,
                "messages": [{"role": "user", "content": prompt}],
            }
            if model == "gpt-4o":
                kwargs["temperature"] = 0.0
                kwargs["max_tokens"] = 4096

            response = client.chat.completions.create(**kwargs)
            return response

        elif model.startswith("claude-"):
            kwargs = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "response_model": response_structure,
                "max_tokens": 4096,
            }
            response = client.messages.create(**kwargs)
            return response

    except Exception as e:
        print(f"Error in query_llm: {str(e)}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return None


def load_question(question_dir: Path) -> str:
    """Load question input.txt from a directory."""
    input_file = question_dir / "input.txt"

    if input_file.exists():
        return input_file.read_text()
    return ""


def find_questions_in_folder(folder_path: Path) -> List[Path]:
    """Find all question directories in a folder (recursively)."""
    questions = []

    # Look for directories containing input.txt
    for input_file in folder_path.rglob("input.txt"):
        questions.append(input_file.parent)

    return sorted(questions)


def evaluate_question(client, model: str, question_path: Path, delay: float = 1.0) -> Optional[dict]:
    """Evaluate a single question using LLM."""
    question_content = load_question(question_path)

    if not question_content:
        print(f"  Skipping {question_path}: No input.txt found")
        return None

    prompt = EVALUATION_PROMPT.format(question_content=question_content)

    time.sleep(delay)  # Rate limiting

    response = query_llm(client, prompt, model, QuestionEvaluation)

    if response is None:
        print(f"  Failed to evaluate {question_path}")
        return None

    # Build result dictionary
    result = {
        "question_path": str(question_path),
        "technical_soundness": response.technical_soundness,
        "technical_soundness_explanation": response.technical_soundness_explanation,
        "clearness": response.clearness,
        "clearness_explanation": response.clearness_explanation,
        "technical_depth": response.technical_depth,
        "technical_depth_explanation": response.technical_depth_explanation,
        "overall_quality": response.overall_quality,
        "overall_quality_explanation": response.overall_quality_explanation,
    }

    return result


def main():
    parser = argparse.ArgumentParser(
        description='Evaluate question quality using LLM'
    )
    parser.add_argument(
        '--folder',
        type=str,
        required=True,
        help='Path to folder containing questions to evaluate'
    )
    parser.add_argument(
        '--model',
        type=str,
        default='gpt-4o',
        help='Model to use for evaluation (default: gpt-4o)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='Output JSON file path (default: evaluation_results.json in the input folder)'
    )
    parser.add_argument(
        '--delay',
        type=float,
        default=1.0,
        help='Delay between API calls in seconds (default: 1.0)'
    )

    args = parser.parse_args()

    folder_path = Path(args.folder)
    if not folder_path.exists():
        print(f"Error: Folder {folder_path} does not exist")
        sys.exit(1)

    # Set output path
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = folder_path / "evaluation_results.json"

    print(f"Evaluating questions in: {folder_path}")
    print(f"Using model: {args.model}")
    print(f"Output will be saved to: {output_path}")

    # Initialize LLM client
    try:
        client = initialize_client(args.model)
        print(f"Initialized {args.model} client")
    except Exception as e:
        print(f"Error initializing client: {e}")
        sys.exit(1)

    # Find all questions
    questions = find_questions_in_folder(folder_path)
    print(f"Found {len(questions)} questions to evaluate")

    if len(questions) == 0:
        print("No questions found. Make sure the folder contains subdirectories with input.txt files.")
        sys.exit(1)

    # Evaluate each question
    results = []
    for i, question_path in enumerate(questions, 1):
        print(f"[{i}/{len(questions)}] Evaluating: {question_path.relative_to(folder_path)}")

        result = evaluate_question(client, args.model, question_path, args.delay)

        if result:
            results.append(result)
            print(f"  Technical Soundness: {result['technical_soundness']}/3")
            print(f"  Clearness: {result['clearness']}/4")
            print(f"  Technical Depth: {result['technical_depth']}/5")
            print(f"  Overall Quality: {result['overall_quality']}/5")

    # Save results
    print(f"\nSaving {len(results)} evaluations to {output_path}")
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)

    # Print summary statistics
    if results:
        print("\n" + "=" * 60)
        print("SUMMARY STATISTICS")
        print("=" * 60)

        avg_soundness = sum(r['technical_soundness'] for r in results) / len(results)
        avg_clearness = sum(r['clearness'] for r in results) / len(results)
        avg_depth = sum(r['technical_depth'] for r in results) / len(results)
        avg_quality = sum(r['overall_quality'] for r in results) / len(results)

        print(f"Total questions evaluated: {len(results)}")
        print(f"Average Technical Soundness: {avg_soundness:.2f}/3")
        print(f"Average Clearness: {avg_clearness:.2f}/4")
        print(f"Average Technical Depth: {avg_depth:.2f}/5")
        print(f"Average Overall Quality: {avg_quality:.2f}/5")

        # Quality distribution
        print("\nOverall Quality Distribution:")
        quality_labels = {1: "Reject", 2: "Major revision", 3: "Minor revision", 4: "Accept", 5: "Best candidate"}
        quality_dist = {}
        for r in results:
            q = r['overall_quality']
            quality_dist[q] = quality_dist.get(q, 0) + 1
        for q in sorted(quality_dist.keys()):
            print(f"  {q} ({quality_labels[q]}): {quality_dist[q]} questions ({100*quality_dist[q]/len(results):.1f}%)")

    print("\nDone!")


if __name__ == "__main__":
    main()