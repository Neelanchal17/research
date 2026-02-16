import argparse
import sys
import os
import base64
import json
from openai import OpenAI
from typing import List, Optional, Tuple
import importlib.util
from dotenv import load_dotenv
import instructor
from pydantic import BaseModel
import time
from io import BytesIO

# Load environment variables
load_dotenv()

# Initialize API keys
openai_api_key = os.getenv("OPENAI_API_KEY")
anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
gemini_api_key = os.getenv("GEMINI_API_KEY")
deepseek_api_key = os.getenv("DEEPSEEK_API_KEY")
grok_api_key = os.getenv("GROK_API_KEY")

# SGLang endpoint configuration
sglang_base_url = os.getenv("SGLANG_BASE_URL", "http://192.17.100.191:30000/v1")

# check if the api keys are set
if not openai_api_key:
    raise ValueError("OPENAI_API_KEY is not set. Check your .env file.")
# if not anthropic_api_key:
#     raise ValueError("ANTHROPIC_API_KEY is not set. Check your .env file.")
# if not gemini_api_key:
#     raise ValueError("GEMINI_API_KEY is not set. Check your .env file.")
# if not deepseek_api_key:
#     raise ValueError("DEEPSEEK_API_KEY is not set. Check your .env file.")
# if not grok_api_key:
#     raise ValueError("GROK_API_KEY is not set. Check your .env file.")

# Initialize clients based on model type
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
    
    elif model.startswith("sglang-"):
        # SGLang uses OpenAI-compatible API, no API key required for local deployment
        return instructor.from_openai(
            OpenAI(api_key="EMPTY", base_url=sglang_base_url),
            mode=instructor.Mode.JSON,
        )
    
    else:
        raise ValueError(f"Unsupported model: {model}")

def load_output_structure(output_structure_path: str):
    """Load the output structure from the given path."""
    spec = importlib.util.spec_from_file_location("output_structure", output_structure_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Response_structure

def extract_prompt(prompt_path: str) -> str:
    """Extract the prompt from the input.txt file."""
    try:
        with open(prompt_path, "r") as f:
            prompt = f.read()
        return prompt.strip()
    except FileNotFoundError:
        raise FileNotFoundError(f"Could not find prompt file at {prompt_path}")
    except Exception as e:
        raise Exception(f"Error reading prompt file: {str(e)}")

def collect_image_paths(image_dir: str) -> List[str]:
    """Check for an 'images' folder and return list of image file paths if exists."""
    if not os.path.isdir(image_dir):
        return []

    image_files = [
        os.path.join(image_dir, f)
        for f in os.listdir(image_dir)
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp"))
    ]
    return image_files

def encode_image_to_base64(image_path: str) -> str:
    """Encodes an image file as a base64 string for use in vision-enabled LLMs."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")

def query_llm(prompt: str, model: str, image_paths: Optional[List[str]] = None, response_structure: Optional[BaseModel] = None):
    """Queries the LLM with optional image inputs."""
    try:
        client = initialize_client(model)
        
        # Handle different model types
        if model.startswith(("gpt-", "o1", "o3", "o4")):
            return query_openai_model(client, prompt, model, image_paths, response_structure)
        elif model.startswith("claude-"):
            return query_claude_model(client, prompt, model, image_paths, response_structure)
        elif model.startswith("gemini-"):
            return query_gemini_model(client, prompt, model, image_paths, response_structure)
        elif model.startswith("deepseek-"):
            return query_deepseek_model(client, prompt, model, image_paths, response_structure)
        elif model.startswith("grok-"):
            return query_grok_model(client, prompt, model, image_paths, response_structure)
        elif model.startswith("sglang-"):
            return query_sglang_model(client, prompt, model, image_paths, response_structure)
        else:
            raise ValueError(f"Unsupported model: {model}")
            
    except Exception as e:
        print(f"Error in query_llm: {str(e)}")
        print(f"   Model: {model}")
        print(f"   Error type: {type(e).__name__}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return f"API call failed: {e}", 0

def query_openai_model(client, prompt: str, model: str, image_paths: Optional[List[str]] = None, response_structure: Optional[BaseModel] = None):
    """Query OpenAI models."""
    try:
        if image_paths:
            print("Adding images to prompt")
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt}
                    ] + [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{img_path.split('.')[-1]};base64,{encode_image_to_base64(img_path)}"
                            }
                        }
                        for img_path in image_paths
                    ]
                }
            ]
        else:
            messages = [{"role": "user", "content": prompt}]
        
        # Add model-specific parameters
        kwargs = {
            "model": model,
            "response_model": response_structure,
            "messages": messages,
        }
        
        # Add reasoning effort for o3 and o4 models
        if model in ["o3", "o4-mini"]:
            kwargs["reasoning_effort"] = "high"
        
        # Add temperature for gpt-4o
        if model == "gpt-4o":
            kwargs["temperature"] = 0.0
            kwargs["max_tokens"] = 4096
        
        print(f"Making OpenAI API call with model: {model}")
        print(f"   Messages: {len(messages)} message(s)")
        print(f"   Response structure: {response_structure}")
        
        response = client.chat.completions.create(**kwargs)
        
        # Handle token counting for instructor-wrapped responses
        try:
            if hasattr(response, '_raw_response') and hasattr(response._raw_response, 'usage'):
                completion_tokens = response._raw_response.usage.completion_tokens
            elif hasattr(response, 'usage') and hasattr(response.usage, 'completion_tokens'):
                completion_tokens = response.usage.completion_tokens
            else:
                completion_tokens = 0
                print("Warning: Could not determine token usage, setting to 0")
        except AttributeError:
            completion_tokens = 0
            print("Warning: Could not access token usage information")
        
        print(f"OpenAI API call successful. Tokens used: {completion_tokens}")
        return response, completion_tokens
        
    except Exception as e:
        print(f"OpenAI API call failed: {str(e)}")
        print(f"   Model: {model}")
        print(f"   Error type: {type(e).__name__}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return f"OpenAI API call failed: {e}", 0

def query_claude_model(client, prompt: str, model: str, image_paths: Optional[List[str]] = None, response_structure: Optional[BaseModel] = None):
    """Query Claude models."""
    try:
        content = []
        content.append({"type": "text", "text": prompt})
        
        if image_paths:
            print("Adding images to prompt")
            for img_path in image_paths:
                content.append({
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": f"image/{img_path.split('.')[-1]}", 
                        "data": encode_image_to_base64(img_path)
                    }
                })
        
        messages = [{"role": "user", "content": content}]
        
        kwargs = {
            "model": model,
            "messages": messages,
            "response_model": response_structure,
        }
        
        # Add thinking for claude-3-7-sonnet-20250219
        if model == "claude-3-7-sonnet-20250219":
            kwargs["max_tokens"] = 20000
            kwargs["thinking"] = {
                "type": "enabled",
                "budget_tokens": 16000
            }
        else:
            kwargs["max_tokens"] = 4096
        
        print(f"Making Claude API call with model: {model}")
        print(f"   Messages: {len(messages)} message(s)")
        print(f"   Response structure: {response_structure}")
        
        response = client.messages.create(**kwargs)
        
        # Handle token counting for instructor-wrapped responses
        try:
            if hasattr(response, '_raw_response') and hasattr(response._raw_response, 'usage'):
                completion_tokens = response._raw_response.usage.output_tokens
            elif hasattr(response, 'usage') and hasattr(response.usage, 'output_tokens'):
                completion_tokens = response.usage.output_tokens
            else:
                completion_tokens = 0
                print("Warning: Could not determine token usage, setting to 0")
        except AttributeError:
            completion_tokens = 0
            print("Warning: Could not access token usage information")
        
        print(f"Claude API call successful. Tokens used: {completion_tokens}")
        return response, completion_tokens
        
    except Exception as e:
        print(f"Claude API call failed: {str(e)}")
        print(f"   Model: {model}")
        print(f"   Error type: {type(e).__name__}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return f"Claude API call failed: {e}", 0

def query_gemini_model(client, prompt: str, model: str, image_paths: Optional[List[str]] = None, response_structure: Optional[BaseModel] = None):
    """Query Gemini models."""
    try:
        # Note: Gemini models currently don't support images in this implementation
        if image_paths:
            print("Gemini models don't support images in this implementation")
            return f"Gemini models don't support images", 0
        
        message = [
            {
                "role": "user",
                "content": [prompt],
            }
        ]
        
        print(f"Making Gemini API call with model: {model}")
        print(f"   Messages: {len(message)} message(s)")
        print(f"   Response structure: {response_structure}")
        
        response = client.messages.create(
            messages=message,
            response_model=response_structure
        )
        
        # Handle token counting for instructor-wrapped responses
        try:
            if hasattr(response, '_raw_response') and hasattr(response._raw_response, 'usage_metadata'):
                completion_tokens = response._raw_response.usage_metadata.candidates_token_count
            elif hasattr(response, 'usage_metadata') and hasattr(response.usage_metadata, 'candidates_token_count'):
                completion_tokens = response.usage_metadata.candidates_token_count
            else:
                completion_tokens = 0
                print("Warning: Could not determine token usage, setting to 0")
        except AttributeError:
            completion_tokens = 0
            print("Warning: Could not access token usage information")
        
        print(f"Gemini API call successful. Tokens used: {completion_tokens}")
        return response, completion_tokens
        
    except Exception as e:
        print(f"Gemini API call failed: {str(e)}")
        print(f"   Model: {model}")
        print(f"   Error type: {type(e).__name__}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return f"Gemini API call failed: {e}", 0

def query_deepseek_model(client, prompt: str, model: str, image_paths: Optional[List[str]] = None, response_structure: Optional[BaseModel] = None):
    """Query DeepSeek models."""
    try:
        # Note: DeepSeek models currently don't support images in this implementation
        if image_paths:
            print("DeepSeek models don't support images in this implementation")
            return f"DeepSeek models don't support images", 0
        
        messages = [{"role": "user", "content": prompt}]
        
        print(f"Making DeepSeek API call with model: {model}")
        print(f"   Messages: {len(messages)} message(s)")
        print(f"   Response structure: {response_structure}")
        
        response = client.chat.completions.create(
            model=model,
            response_model=response_structure,
            messages=messages,
        )
        
        # Handle token counting for instructor-wrapped responses
        try:
            if hasattr(response, '_raw_response') and hasattr(response._raw_response, 'usage'):
                completion_tokens = response._raw_response.usage.completion_tokens
            elif hasattr(response, 'usage') and hasattr(response.usage, 'completion_tokens'):
                completion_tokens = response.usage.completion_tokens
            else:
                completion_tokens = 0
                print("Warning: Could not determine token usage, setting to 0")
        except AttributeError:
            completion_tokens = 0
            print("Warning: Could not access token usage information")
        
        print(f"DeepSeek API call successful. Tokens used: {completion_tokens}")
        return response, completion_tokens
        
    except Exception as e:
        print(f"DeepSeek API call failed: {str(e)}")
        print(f"   Model: {model}")
        print(f"   Error type: {type(e).__name__}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return f"DeepSeek API call failed: {e}", 0

def query_grok_model(client, prompt: str, model: str, image_paths: Optional[List[str]] = None, response_structure: Optional[BaseModel] = None):
    """Query Grok models."""
    try:
        # Note: Grok models currently don't support images in this implementation
        if image_paths:
            print("Grok models don't support images in this implementation")
            return f"Grok models don't support images", 0
        
        messages = [{"role": "user", "content": prompt}]
        
        print(f"Making Grok API call with model: {model}")
        print(f"   Messages: {len(messages)} message(s)")
        print(f"   Response structure: {response_structure}")
        
        response = client.chat.completions.create(
            # model=model,
            response_model=response_structure,
            messages=messages,
        )
        
        # Handle token counting for instructor-wrapped responses
        try:
            # Try to access the raw response for token information
            if hasattr(response, '_raw_response') and hasattr(response._raw_response, 'usage'):
                completion_tokens = response._raw_response.usage.completion_tokens
            elif hasattr(response, 'usage') and hasattr(response.usage, 'completion_tokens'):
                completion_tokens = response.usage.completion_tokens
            else:
                # Fallback: estimate tokens or set to 0
                completion_tokens = 0
                print("Warning: Could not determine token usage, setting to 0")
        except AttributeError:
            print(response)
            completion_tokens = 0
            print("Warning: Could not access token usage information")
        
        print(f"Grok API call successful. Tokens used: {completion_tokens}")
        return response, completion_tokens
        
    except Exception as e:
        print(f"Grok API call failed: {str(e)}")
        print(f"   Model: {model}")
        print(f"   Error type: {type(e).__name__}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return f"Grok API call failed: {e}", 0

def query_sglang_model(client, prompt: str, model: str, image_paths: Optional[List[str]] = None, response_structure: Optional[BaseModel] = None):
    """Query SGLang-hosted models (OpenAI-compatible API)."""
    try:
        # Extract the actual model name from the sglang- prefix
        # e.g., "sglang-gpt-oss-120b" -> "openai/gpt-oss-120b"
        actual_model = model.replace("sglang-", "openai/")
        
        if image_paths:
            print("Adding images to prompt")
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt}
                    ] + [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{img_path.split('.')[-1]};base64,{encode_image_to_base64(img_path)}"
                            }
                        }
                        for img_path in image_paths
                    ]
                }
            ]
        else:
            messages = [{"role": "user", "content": prompt}]
        
        kwargs = {
            "model": actual_model,
            "response_model": response_structure,
            "messages": messages,
            "max_tokens": 4096,
        }
        
        print(f"Making SGLang API call with model: {actual_model}")
        print(f"   Endpoint: {sglang_base_url}")
        print(f"   Messages: {len(messages)} message(s)")
        print(f"   Response structure: {response_structure}")
        
        response = client.chat.completions.create(**kwargs)
        
        # Handle token counting for instructor-wrapped responses
        try:
            if hasattr(response, '_raw_response') and hasattr(response._raw_response, 'usage'):
                completion_tokens = response._raw_response.usage.completion_tokens
            elif hasattr(response, 'usage') and hasattr(response.usage, 'completion_tokens'):
                completion_tokens = response.usage.completion_tokens
            else:
                completion_tokens = 0
                print("Warning: Could not determine token usage, setting to 0")
        except AttributeError:
            completion_tokens = 0
            print("Warning: Could not access token usage information")
        
        print(f"SGLang API call successful. Tokens used: {completion_tokens}")
        return response, completion_tokens
        
    except Exception as e:
        print(f"SGLang API call failed: {str(e)}")
        print(f"   Model: {model}")
        print(f"   Endpoint: {sglang_base_url}")
        print(f"   Error type: {type(e).__name__}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return f"SGLang API call failed: {e}", 0

def load_evaluator(evaluator_path: str):
    """Load the evaluator module from the given path and handle imports for local modules."""
    try:
        # Get the directory containing the evaluator
        evaluator_dir = os.path.dirname(evaluator_path)
        
        # Temporarily add the evaluator directory to sys.path
        sys.path.insert(0, evaluator_dir)
        
        # Load the evaluator module
        spec = importlib.util.spec_from_file_location("evaluator", evaluator_path)
        evaluator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(evaluator)
        
        # Get the evaluate function
        evaluate_fn = evaluator.evaluate_llm_response
        
        # Remove the directory from sys.path to avoid conflicts
        sys.path.pop(0)
        
        return evaluate_fn
    except Exception as e:
        print(f"Error loading evaluator: {str(e)}")
        raise

def run_task_k_times(task_path: str, k=3, model="gpt-4o", log_dir="logs", delay_between_queries=3):
    """Run the task evaluation k times for a specific task."""
    prompt_path = os.path.join(task_path, "input.txt")
    evaluator_path = os.path.join(task_path, "evaluate.py")
    images_dir = os.path.join(task_path, "images")
    log_dir = os.path.join(task_path, "logs")  # save log inside task folder
    output_structure_path = os.path.join(task_path, "output_structure.py")
    
    if not os.path.exists(output_structure_path):
        print(f"Skipping {task_path}: Missing output_structure.py")
        return

    try:
        Response_structure = load_output_structure(output_structure_path)
        print(f"Loaded output structure from {output_structure_path}")
    except Exception as e:
        print(f"Failed to load output structure from {output_structure_path}: {str(e)}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return

    if not os.path.exists(prompt_path) or not os.path.exists(evaluator_path):
        print(f"Skipping {task_path}: Missing input.txt or evaluate.py")
        return
    
    print(f"Processing task: {os.path.basename(task_path)}")

    # Check for images and model compatibility
    image_paths = collect_image_paths(images_dir)
    if image_paths and model.startswith(("gemini-", "deepseek-", "grok-")):
        print(f"Model {model} doesn't support images, skipping task {os.path.basename(task_path)}")
        return

    try:
        prompt = extract_prompt(prompt_path)
        print(f"Loaded prompt from {prompt_path}")
        print(f"   Prompt length: {len(prompt)} characters")
    except Exception as e:
        print(f"Failed to load prompt from {prompt_path}: {str(e)}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return

    try:
        evaluate_fn = load_evaluator(evaluator_path)
        print(f"Loaded evaluator from {evaluator_path}")
    except Exception as e:
        print(f"Failed to load evaluator from {evaluator_path}: {str(e)}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return

    for i in range(k):
        print(f"Running trial {i + 1} of {k} for {os.path.basename(task_path)}")
        if i > 0:
            print(f"Waiting {delay_between_queries} seconds before next API call...")
            time.sleep(delay_between_queries)
            
        try:
            response, completion_tokens = query_llm(prompt, model=model, image_paths=image_paths, response_structure=Response_structure)
            
            if response and not isinstance(response, str):  # Check if response is not an error string
                print(f"API call successful, evaluating response...")
                try:
                    passed, detailed_result, score, _ = evaluate_fn(response)
                    print(f"Evaluation completed: passed={passed}, score={score}")
                except Exception as eval_error:
                    print(f"Evaluation failed: {str(eval_error)}")
                    import traceback
                    print(f"   Evaluation traceback: {traceback.format_exc()}")
                    passed, detailed_result, score, _ = False, {}, 0, 0
            else:
                print(f"API call failed or returned error string: {response}")
                passed, detailed_result, score, _ = False, {}, 0, 0

        except Exception as api_error:
            print(f"Unexpected error during API call: {str(api_error)}")
            import traceback
            print(f"   API call traceback: {traceback.format_exc()}")
            passed, detailed_result, score, _ = False, {}, 0, 0
            completion_tokens = 0

        # Create log filename based on model
        model_safe = model.replace("-", "_").replace(".", "_")
        log_file = os.path.join(log_dir, f"{os.path.basename(task_path)}_log_{model_safe}_{i}.jsonl")
        
        log_entry = {
            "completion_tokens": completion_tokens,
            "response": str(response),
            "passed": passed,
            "evaluation_result": detailed_result,
            "score": score,
        }
        
        # Convert log_entry to be JSON serializable
        def convert_to_serializable(obj):
            if hasattr(obj, "item"):  # Handle NumPy types
                return obj.item()
            elif hasattr(obj, "__dict__"):  # Handle custom objects
                return {k: convert_to_serializable(v) for k, v in obj.__dict__.items()}
            elif isinstance(obj, dict):
                return {k: convert_to_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [convert_to_serializable(item) for item in obj]
            elif isinstance(obj, (int, float, str, bool, type(None))):
                return obj
            else:
                return str(obj)  # Convert any other types to string
                
        log_entry = convert_to_serializable(log_entry)
        
        try:
            with open(log_file, "w") as logf:
                logf.write(json.dumps(log_entry) + "\n")
            print(f"Log saved to {log_file}")
        except Exception as log_error:
            print(f"Failed to save log to {log_file}: {str(log_error)}")
        
        print(f"Trial {i + 1} for {os.path.basename(task_path)} completed: passed={passed}, score={score}")
        print("-" * 80)

# 

def main():
    parser = argparse.ArgumentParser(description='Run task evaluation with unified model support across multiple tasks or a single task')
    parser.add_argument('--model', type=str, default='gpt-4o', 
                       help='Model to use (default: gpt-4o). Supported models: gpt-4o, o1, o3, o4-mini, claude-3-7-sonnet-20250219, gemini-2.5-pro-preview-03-25, gemini-2.0-flash, deepseek-chat, deepseek-reasoner, grok-4-0709, sglang-gpt-oss-120b')
    parser.add_argument('--log_dir', type=str, default='logs', help='Directory to store logs (default: logs)')
    parser.add_argument('--k', type=int, default=1, help='Number of trials to run (default: 1)')
    parser.add_argument('--task_dir', type=str, help='Directory containing task folders (use this for multiple tasks)')
    parser.add_argument('--task_path', type=str, help='Path to a single task folder (use this for single task evaluation)')
    parser.add_argument('--delay', type=int, default=3, help='Delay between API calls in seconds (default: 3)')
    parser.add_argument('--sglang_url', type=str, default=None, help='SGLang endpoint URL (default: http://192.17.100.191:30000/v1)')
    
    args = parser.parse_args()
    
    # Update SGLang URL if provided via command line
    global sglang_base_url
    if args.sglang_url:
        sglang_base_url = args.sglang_url
    
    # Validate that either task_dir or task_path is provided, but not both
    if args.task_dir and args.task_path:
        print("Error: Please provide either --task_dir or --task_path, not both")
        return
    elif not args.task_dir and not args.task_path:
        print("Error: Please provide either --task_dir or --task_path")
        return
    
    # Validate model
    supported_models = [
        "gpt-4o", "o1", "o3", "o4-mini",
        "claude-3-7-sonnet-20250219",
        "gemini-2.5-pro-preview-03-25", "gemini-2.0-flash",
        "deepseek-chat", "deepseek-reasoner",
        "grok-4-0709",
        "sglang-gpt-oss-120b",  # SGLang models
    ]
    
    if args.model not in supported_models and not args.model.startswith("sglang-"):
        print(f"Warning: Model {args.model} is not in the supported list: {supported_models}")
        print("Attempting to use anyway...")
    
    # Handle single task evaluation
    if args.task_path:
        if not os.path.exists(args.task_path):
            print(f"Error: Task path {args.task_path} does not exist")
            return
        if not os.path.isdir(args.task_path):
            print(f"Error: {args.task_path} is not a directory")
            return
        
        print(f"Evaluating single task: {args.task_path}")
        run_task_k_times(task_path=args.task_path, k=args.k, model=args.model, delay_between_queries=args.delay)
        return
    
    # Handle multiple tasks evaluation (existing logic)
    if args.task_dir:
        # Process all subfolders in the task directory
        subfolders = [f for f in os.listdir(args.task_dir) 
                     if os.path.isdir(os.path.join(args.task_dir, f))]
        
        for subfolder in subfolders:
            task_path = os.path.join(args.task_dir, subfolder)
            run_task_k_times(task_path=task_path, k=args.k, model=args.model, delay_between_queries=args.delay)

if __name__ == "__main__":
    main()