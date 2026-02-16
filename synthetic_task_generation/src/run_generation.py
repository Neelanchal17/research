import argparse
import os
import json
from openai import OpenAI
from typing import Optional
from dotenv import load_dotenv
import instructor
from pydantic import BaseModel

# Load environment variables
load_dotenv()

# Initialize API keys
openai_api_key = os.getenv("OPENAI_API_KEY")
anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
gemini_api_key = os.getenv("GEMINI_API_KEY")
deepseek_api_key = os.getenv("DEEPSEEK_API_KEY")
grok_api_key = os.getenv("GROK_API_KEY")

# Supported models
SUPPORTED_MODELS = [
    "gpt-4o", "o1", "o3", "o4-mini",
    "claude-3-7-sonnet-20250219",
    "gemini-2.5-pro-preview-03-25", "gemini-2.0-flash",
    "deepseek-chat", "deepseek-reasoner",
    "grok-4-0709"
]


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

    elif model.startswith("gemini-"):
        if not gemini_api_key:
            raise ValueError("GEMINI_API_KEY is not set. Check your .env file.")

        try:
            import google.generativeai as genai
            genai.configure(api_key=gemini_api_key)
            return instructor.from_gemini(
                client=genai.GenerativeModel(model_name=f"models/{model}")
            )
        except ImportError:
            raise ImportError("google.generativeai module not found. Please install it with: pip install google-generativeai")

    elif model.startswith("deepseek-"):
        if not deepseek_api_key:
            raise ValueError("DEEPSEEK_API_KEY is not set. Check your .env file.")

        return instructor.from_openai(
            OpenAI(api_key=deepseek_api_key, base_url="https://api.deepseek.com"),
            mode=instructor.Mode.MD_JSON,
        )

    elif model.startswith("grok-"):
        if not grok_api_key:
            raise ValueError("GROK_API_KEY is not set. Check your .env file.")

        return instructor.from_provider(f"xai/{model}", api_key=grok_api_key)

    else:
        raise ValueError(f"Unsupported model: {model}")


def read_file(file_path: str) -> str:
    """Read and return the contents of a file."""
    with open(file_path, "r") as f:
        return f.read().strip()


def build_prompt(template: str, requirements: str, corpus: str) -> str:
    """Build the generation prompt from template, requirements, and corpus."""
    prompt = f"""You are a benchmark question generator. Your task is to generate high-quality LLM benchmarking questions.

## Question Template
{template}

## Question Requirements
{requirements}

## Source Corpus
{corpus}

Based on the template, requirements, and corpus provided above, generate benchmarking questions that follow the specified format and meet all requirements.
"""
    return prompt


def query_openai_model(client, prompt: str, model: str, response_structure: Optional[BaseModel] = None):
    """Query OpenAI models."""
    messages = [{"role": "user", "content": prompt}]

    kwargs = {
        "model": model,
        "response_model": response_structure,
        "messages": messages,
    }

    if model in ["o3", "o4-mini"]:
        kwargs["reasoning_effort"] = "high"

    if model == "gpt-4o":
        kwargs["temperature"] = 0.0
        kwargs["max_tokens"] = 4096

    response = client.chat.completions.create(**kwargs)
    return response


def query_claude_model(client, prompt: str, model: str, response_structure: Optional[BaseModel] = None):
    """Query Claude models."""
    content = [{"type": "text", "text": prompt}]
    messages = [{"role": "user", "content": content}]

    kwargs = {
        "model": model,
        "messages": messages,
        "response_model": response_structure,
    }

    if model == "claude-3-7-sonnet-20250219":
        kwargs["max_tokens"] = 20000
        kwargs["thinking"] = {
            "type": "enabled",
            "budget_tokens": 16000
        }
    else:
        kwargs["max_tokens"] = 4096

    response = client.messages.create(**kwargs)
    return response


def query_gemini_model(client, prompt: str, response_structure: Optional[BaseModel] = None):
    """Query Gemini models."""
    message = [
        {
            "role": "user",
            "content": [prompt],
        }
    ]

    response = client.messages.create(
        messages=message,
        response_model=response_structure
    )
    return response


def query_deepseek_model(client, prompt: str, model: str, response_structure: Optional[BaseModel] = None):
    """Query DeepSeek models."""
    messages = [{"role": "user", "content": prompt}]

    response = client.chat.completions.create(
        model=model,
        response_model=response_structure,
        messages=messages,
    )
    return response


def query_grok_model(client, prompt: str, response_structure: Optional[BaseModel] = None):
    """Query Grok models."""
    messages = [{"role": "user", "content": prompt}]

    response = client.chat.completions.create(
        response_model=response_structure,
        messages=messages,
    )
    return response


def query_llm(prompt: str, model: str, response_structure: Optional[BaseModel] = None):
    """Query the LLM with the given prompt."""
    client = initialize_client(model)

    if model.startswith(("gpt-", "o1", "o3", "o4")):
        return query_openai_model(client, prompt, model, response_structure)
    elif model.startswith("claude-"):
        return query_claude_model(client, prompt, model, response_structure)
    elif model.startswith("gemini-"):
        return query_gemini_model(client, prompt, response_structure)
    elif model.startswith("deepseek-"):
        return query_deepseek_model(client, prompt, model, response_structure)
    elif model.startswith("grok-"):
        return query_grok_model(client, prompt, response_structure)
    else:
        raise ValueError(f"Unsupported model: {model}")


def generate_questions(template_path: str, requirements_path: str, corpus_path: str,
                       model: str, output_path: str, response_structure: Optional[BaseModel] = None):
    """Generate benchmarking questions using the specified model."""
    print(f"Loading input files...")
    template = read_file(template_path)
    requirements = read_file(requirements_path)
    corpus = read_file(corpus_path)

    print(f"Building prompt...")
    prompt = build_prompt(template, requirements, corpus)

    print(f"Querying {model}...")
    response = query_llm(prompt, model, response_structure)

    # Convert response to serializable format
    if hasattr(response, "model_dump"):
        result = response.model_dump()
    elif hasattr(response, "__dict__"):
        result = response.__dict__
    else:
        result = str(response)

    # Save output
    print(f"Saving output to {output_path}...")
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2, default=str)

    print(f"Generation complete!")
    return result


def main():
    parser = argparse.ArgumentParser(
        description='Generate LLM benchmarking questions from template, requirements, and corpus'
    )
    parser.add_argument('--template', type=str, required=True,
                        help='Path to the question template file')
    parser.add_argument('--requirements', type=str, required=True,
                        help='Path to the question requirements file')
    parser.add_argument('--corpus', type=str, required=True,
                        help='Path to the corpus file')
    parser.add_argument('--model', type=str, default='gpt-4o',
                        help=f'Model to use (default: gpt-4o). Supported: {", ".join(SUPPORTED_MODELS)}')
    parser.add_argument('--output', type=str, default='generated_questions.json',
                        help='Path to save generated questions (default: generated_questions.json)')

    args = parser.parse_args()

    # Validate input files exist
    for path, name in [(args.template, 'template'), (args.requirements, 'requirements'), (args.corpus, 'corpus')]:
        if not os.path.exists(path):
            print(f"Error: {name} file not found: {path}")
            return

    # Validate model
    if args.model not in SUPPORTED_MODELS:
        print(f"Warning: Model {args.model} is not in the supported list: {SUPPORTED_MODELS}")
        print("Attempting to use anyway...")

    generate_questions(
        template_path=args.template,
        requirements_path=args.requirements,
        corpus_path=args.corpus,
        model=args.model,
        output_path=args.output
    )


if __name__ == "__main__":
    main()
