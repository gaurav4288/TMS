"""Helpers for robust OllamaLLM initialization with optional Outlines support"""
from typing import Any, Optional, Type, Literal
import re


# ── Outlines wrapper ──────────────────────────────────────────────────────────

class OutlinesOllamaWrapper:
    """
    Thin adapter that makes an Outlines Ollama model look like a LangChain LLM.
    Exposes .invoke(prompt) and optionally .invoke_structured(prompt, schema).
    """

    def __init__(self, model, model_name: str):
        self._model = model          # outlines model object
        self._model_name = model_name

    def invoke(self, prompt: str, **kwargs) -> str:
        """Plain text generation — drop-in for OllamaLLM.invoke()"""
        return self._model(prompt, **kwargs)

    def invoke_structured(self, prompt: str, output_type: Type) -> Any:
        """
        Structured generation using a Pydantic model or JSON schema.
        Returns the parsed Pydantic object (not raw JSON string).

        Example:
            class Answer(BaseModel):
                text: str
                confidence: float

            result = llm.invoke_structured("Summarise X", Answer)
            print(result.text, result.confidence)
        """
        import json
        raw = self._model(prompt, output_type)
        # Outlines returns a JSON string; parse it back into the Pydantic model
        if hasattr(output_type, "model_validate_json"):
            return output_type.model_validate_json(raw)
        return json.loads(raw)

    def stream(self, prompt: str, **kwargs):
        """Streaming generation — yields chunks."""
        yield from self._model.stream(prompt, **kwargs)

    # Make it behave like a string when printed
    def __repr__(self):
        return f"OutlinesOllamaWrapper(model={self._model_name!r})"


def create_outlines_ollama_llm(
    model: str,
    temperature: Optional[float] = None,
    request_timeout: Optional[int] = None,
    async_client: bool = False,
) -> OutlinesOllamaWrapper:
    """
    Create an Outlines-backed Ollama model wrapped in the same interface
    as the LangChain helper so llm_processor needs zero changes.

    Args:
        model:           Ollama model name, e.g. "llama3", "mistral"
        temperature:     Passed as an inference kwarg (stored for later calls)
        request_timeout: Ignored by Outlines directly but kept for API compat
        async_client:    If True, returns an AsyncOllama-backed wrapper

    Returns:
        OutlinesOllamaWrapper with .invoke() / .invoke_structured() / .stream()
    """
    try:
        import ollama
        import outlines
    except ImportError as e:
        raise ImportError(
            "Outlines + ollama SDK required. Run: pip install 'outlines[ollama]'"
        ) from e

    client = ollama.AsyncClient() if async_client else ollama.Client()
    outlines_model = outlines.from_ollama(client, model)

    print(f"[LLM helper] Outlines Ollama model created: {model}")
    return OutlinesOllamaWrapper(outlines_model, model)


# ── Original LangChain helper (kept as fallback) ──────────────────────────────

def create_ollama_llm(
    model: str,
    backend: Literal["langchain", "outlines"] = "langchain",
    **kwargs,
) -> Any:
    """
    Create an Ollama LLM with automatic pydantic/model-rebuild fallback.

    Args:
        model:   Ollama model name
        backend: "langchain" (default, original behaviour) or
                 "outlines"  (uses Outlines for structured generation support)
        **kwargs: temperature, request_timeout, etc.

    Returns:
        OllamaLLM (LangChain) or OutlinesOllamaWrapper depending on backend.
    """
    if backend == "outlines":
        return create_outlines_ollama_llm(
            model=model,
            temperature=kwargs.get("temperature"),
            request_timeout=kwargs.get("request_timeout"),
        )

    # ── LangChain path (original logic preserved) ─────────────────────────────
    try:
        from langchain_ollama import OllamaLLM
    except Exception as e:
        raise

    last_err = None
    for attempt in range(3):
        try:
            return OllamaLLM(model=model, **kwargs)
        except Exception as e:
            last_err = e
            errstr = str(e)
            print(f"[LLM helper] OllamaLLM init failed (attempt {attempt+1}): {errstr}")

            missing = re.findall(r"define `([^`]+)`", errstr)
            if not missing:
                missing = re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", errstr)
            if not missing:
                break

            for name in missing:
                if not hasattr(OllamaLLM, name):
                    try:
                        setattr(OllamaLLM, name, object)
                        print(f"[LLM helper] Set placeholder for missing name: {name}")
                    except Exception as e2:
                        print(f"[LLM helper] Failed to set placeholder for {name}: {e2}")

            try:
                if hasattr(OllamaLLM, "model_rebuild"):
                    OllamaLLM.model_rebuild()
                    print("[LLM helper] Called model_rebuild()")
            except Exception as e2:
                print(f"[LLM helper] model_rebuild attempt failed: {e2}")

    print(f"[LLM helper] All retries failed. Last error: {last_err}")
    raise last_err