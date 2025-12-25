from fastapi import APIRouter, Body
from app.api.controllers import ollama_controller

router = APIRouter(prefix="/api/v1/llm")


@router.post("/chat")
async def chat(body: dict = Body(...)):
    # Expect body: { messages: [{role, content}], prefer_local: bool, model: str }
    messages = body.get("messages") or [{"role": "user", "content": body.get("message", "")}]
    prefer_local = bool(body.get("prefer_local", False))
    # If client doesn't specify a model, controller will use DEFAULT_OLLAMA_MODEL
    model = body.get("model")
    text = await ollama_controller.handle_chat(messages, prefer_local=prefer_local, model=model)
    return {"text": text}


@router.get("/health")
async def health():
    return await ollama_controller.check_health()
