import os
import httpx
import asyncio
from fastapi import HTTPException


def build_prompt_from_messages(messages):
    # Simple concatenation; adapt if you use system/user/assistant roles
    return "\n".join([m.get("content", "") for m in messages])


async def call_remote_provider(messages, timeout=5):
    """If REMOTE_LLM_URL is set in env, try calling it with a short timeout."""
    remote_url = os.environ.get("REMOTE_LLM_URL")
    if not remote_url:
        raise Exception("No remote provider configured")

    payload = {"messages": messages}
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.post(remote_url, json=payload)
        r.raise_for_status()
        j = r.json()
        # Try common keys
        return j.get("text") or j.get("result") or j.get("output") or j


DEFAULT_OLLAMA_MODEL = os.environ.get("DEFAULT_OLLAMA_MODEL", "gpt-oss:20b-cloud")


async def call_ollama(messages, model: str | None = None):
    if model is None:
        model = DEFAULT_OLLAMA_MODEL
    """Call local Ollama HTTP API at default host/port."""
    prompt = build_prompt_from_messages(messages)
    ollama_host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    url = f"{ollama_host}/api/generate"
    payload = {"model": model, "prompt": prompt, "max_tokens": 512, "stream": False}
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        # Ollama may return text in different places; try common keys
        if isinstance(data, dict):
            if "text" in data:
                return data["text"]
            if "output" in data:
                return data["output"]
            if "result" in data:
                return data["result"]
            # older structures may include choices
            if "choices" in data and isinstance(data["choices"], list) and data["choices"]:
                first = data["choices"][0]
                return first.get("text") or first.get("message") or str(first)
        return str(data)


async def handle_chat(messages, prefer_local: bool = False, model: str = "ollama:latest"):
    # If client prefers local, call Ollama first
    if prefer_local:
        try:
            text = await call_ollama(messages, model)
            return text
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Local Ollama error: {e}")

    # Online-first: try remote provider quickly, then fallback to Ollama
    try:
        text = await call_remote_provider(messages, timeout=5)
        return text
    except Exception:
        # fallback
        try:
            text = await call_ollama(messages, model)
            return text
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Both remote and local failed: {e}")


async def check_health():
    status = {"remote": False, "local": False, "local_host": os.environ.get("OLLAMA_HOST", "http://localhost:11434")}
    # remote check
    remote_url = os.environ.get("REMOTE_LLM_URL")
    if remote_url:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                r = await client.get(remote_url)
                status["remote"] = r.status_code == 200
        except Exception:
            status["remote"] = False

    # local Ollama check
    try:
        ollama_host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        async with httpx.AsyncClient(timeout=2.0) as client:
            r = await client.get(f"{ollama_host}/api/models")
            status["local"] = r.status_code == 200
    except Exception:
        status["local"] = False

    return status
