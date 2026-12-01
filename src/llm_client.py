"""Wrapper klien Google GenAI dengan retry, validasi skema Pydantic, dan pelacakan token."""

import os
import time
from typing import Optional, Tuple, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

DEFAULT_MODEL = "gemini-3.1-flash-lite"


class LLMClientError(Exception):
    """Error yang dilempar ketika seluruh percobaan panggilan LLM gagal."""


def create_genai_client(api_key: Optional[str] = None) -> Optional[genai.Client]:
    """Membuat instance genai.Client jika API key tersedia."""
    key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        return None
    return genai.Client(api_key=key)


def _extract_tokens(response) -> Tuple[int, int]:
    usage = getattr(response, "usage_metadata", None)
    if usage is None:
        return 0, 0
    in_tok = getattr(usage, "prompt_token_count", None) or 0
    out_tok = getattr(usage, "candidates_token_count", None) or 0
    return int(in_tok), int(out_tok)


def call_structured_interaction(
    client: genai.Client,
    model: str,
    system_instruction: str,
    prompt_input: str,
    response_model: Type[T],
    temperature: float = 0.1,
    max_retries: int = 3,
) -> Tuple[T, int, int]:
    """Memanggil client.models.generate_content dengan skema JSON tervalidasi Pydantic dan backoff retry."""
    last_err: Optional[Exception] = None

    for attempt in range(max_retries + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt_input,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=response_model,
                    temperature=temperature,
                ),
            )
            raw_text = response.text or ""
            parsed = response_model.model_validate_json(raw_text)
            in_tok, out_tok = _extract_tokens(response)
            return parsed, in_tok, out_tok
        except Exception as exc:
            last_err = exc
            if attempt < max_retries:
                time.sleep(2.0 * (2**attempt))

    raise LLMClientError(f"Gagal memanggil Gemini API setelah {max_retries + 1} percobaan: {last_err}")
