"""Shared single-call baseline. Run with Harbor's LiteLLM dependency on the host."""

import hashlib
import json


def build_prompt(instruction: str, history: str) -> str:
    return (
        f"{instruction.strip()}\n\n"
        "The host will write your answer to the requested file. "
        "Return only the JSON object. The full history follows as JSONL.\n"
        f"{history.rstrip()}\n"
    )


async def predict(model: str, prompt: str) -> tuple[dict, dict]:
    """An overflow or unreadable response gets zero. Surface infrastructure errors."""
    from litellm import ContextWindowExceededError, acompletion

    metadata = {"prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()}
    try:
        response = await acompletion(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=8192,
            timeout=1800,
            num_retries=0,
        )
    except ContextWindowExceededError:
        return {}, {**metadata, "status": "context_overflow"}

    usage = getattr(response, "usage", None)
    if usage is not None:
        metadata.update(
            n_input_tokens=usage.prompt_tokens, n_output_tokens=usage.completion_tokens
        )
    try:
        value = json.loads(response.choices[0].message.content)
    except (ValueError, TypeError, RecursionError):
        value = None
    if not isinstance(value, dict):
        return {}, {**metadata, "status": "unparseable"}
    return value, {**metadata, "status": "parsed"}
