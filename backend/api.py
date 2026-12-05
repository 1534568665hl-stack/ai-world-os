# -*- coding: utf-8 -*-

import logging
import os
import sys

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.core.context_builder import ContextBuilder
from backend.core.event_detector import EventDetector
from backend.core.llm.client import LLMClient
from backend.core.memory_extractor import MemoryExtractor
from backend.core.memory_manager import MemoryManager
from backend.core.prompt_builder import PromptBuilder
from backend.core.relation_updater import RelationUpdater
from backend.core.retriever import Retriever
from backend.core.runtime_factory import build_world_controller
from backend.core.state_manager import StateManager
from backend.core.time_manager import TimeManager
from backend.core.world_event_manager import WorldEventManager
from backend.core.world_loader import WorldLoader


logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI World OS API",
    description="AI World OS 世界交互后端",
    version="0.2.0",
)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=12000)


class ChatResponse(BaseModel):
    response: str


def _build_application():
    world_path = os.path.join(PROJECT_ROOT, "world")
    if not os.path.isdir(world_path):
        raise RuntimeError("World data directory is missing")

    entities = WorldLoader(world_base_path=world_path).load_all()
    retriever = Retriever(entities=entities)
    context_builder = ContextBuilder()
    prompt_builder = PromptBuilder()
    llm_client = LLMClient()
    memory_manager = MemoryManager()
    memory_extractor = MemoryExtractor()

    state_manager = StateManager()
    event_detector = EventDetector()
    relation_updater = RelationUpdater()
    time_manager = TimeManager()
    time_manager.load()
    world_event_manager = WorldEventManager()

    controller = build_world_controller(
        retriever=retriever,
        context_builder=context_builder,
        prompt_builder=prompt_builder,
        state_manager=state_manager,
        event_detector=event_detector,
        relation_updater=relation_updater,
        time_manager=time_manager,
        world_event_manager=world_event_manager,
    )
    return {
        "controller": controller,
        "llm_client": llm_client,
        "memory_manager": memory_manager,
        "memory_extractor": memory_extractor,
        "entity_count": len(entities),
    }


_services = _build_application()


@app.get("/")
def index():
    return {
        "name": "AI World OS",
        "status": "running",
        "version": "0.2.0",
        "entities": _services["entity_count"],
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    user_message = request.message.strip()
    if not user_message:
        raise HTTPException(status_code=422, detail="message cannot be blank")

    memory_manager = _services["memory_manager"]
    memory_manager.add_message("user", user_message)

    controller_result = _services["controller"].process(user_message)
    response = _services["llm_client"].generate_response(
        prompt=controller_result.get("prompt", ""),
        system_instruction=(
            "你是 AI World OS 的世界运行核心。\n"
            "根据世界数据、NPC资料、地点信息、规则和记忆生成连续世界。\n"
            "只能使用提供的数据；NPC必须符合已有设定；保持沉浸式世界模拟。"
        ),
    )

    if not response or response.startswith("Error:"):
        logger.error("LLM response generation failed")
        raise HTTPException(
            status_code=502,
            detail="LLM generation failed; check the server configuration and logs.",
        )

    memory_manager.add_message("assistant", response)
    memories = _services["memory_extractor"].extract(user_message)
    for memory in memories:
        memory_manager.save_entity_memory(
            "player",
            memory["content"],
            memory["importance"],
        )

    return {"response": response}
