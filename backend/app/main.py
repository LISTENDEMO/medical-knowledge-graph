from contextlib import asynccontextmanager
import json
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from backend.app.config import get_settings
from backend.app.conversation_store import ConversationStore
from backend.app.graph_service import GraphService
from backend.app.llm_client import compose_answer, compose_structured_answer
from backend.app.question_planner import apply_memory_context, plan_question


class AskRequest(BaseModel):
    question: str
    session_id: str | None = None


class AskResponse(BaseModel):
    question: str
    intent: str
    answer: str
    result: dict[str, Any]


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    app.state.graph = GraphService(
        uri=settings.neo4j_uri,
        user=settings.neo4j_user,
        password=settings.neo4j_password,
        database=settings.neo4j_database,
    )
    app.state.store = ConversationStore(settings.sqlite_path)
    yield
    app.state.graph.close()


app = FastAPI(title="Medical Knowledge Graph QA", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/ask", response_model=AskResponse)
async def ask(request: AskRequest) -> AskResponse:
    session_id = app.state.store.ensure_session(request.session_id, request.question)
    memory = app.state.store.get_memory(session_id)
    planned_question = apply_memory_context(request.question, memory)
    plan = plan_question(planned_question)
    result = app.state.graph.answer_plan(plan)
    structured_answer = await compose_structured_answer(app.state.settings, request.question, result, memory)
    answer = structured_answer["display_text"]
    app.state.store.add_message(session_id, "user", request.question)
    app.state.store.add_message(
        session_id,
        "assistant",
        answer,
        structured_json=json.dumps({"intent": plan.intent, "result": result, "answer_structured": structured_answer}, ensure_ascii=False),
    )
    app.state.store.update_memory(session_id)
    return AskResponse(
        question=request.question,
        intent=plan.intent,
        answer=answer,
        result=result,
    )


@app.get("/api/sessions")
def list_sessions() -> list[dict[str, Any]]:
    return app.state.store.list_sessions()


@app.post("/api/sessions")
def create_session() -> dict[str, str]:
    session_id = app.state.store.create_session("未命名对话")
    return {"id": session_id}


@app.get("/api/sessions/{session_id}/messages")
def get_session_messages(session_id: str) -> dict[str, Any]:
    return {
        "session_id": session_id,
        "memory": app.state.store.get_memory(session_id),
        "messages": app.state.store.get_messages(session_id, limit=50),
    }


@app.delete("/api/sessions/{session_id}")
def delete_session(session_id: str) -> dict[str, str]:
    app.state.store.delete_session(session_id)
    return {"status": "deleted"}


@app.get("/api/graph/overview")
def graph_overview() -> dict[str, Any]:
    return app.state.graph.overview_graph()


@app.post("/api/chat/stream")
async def chat_stream(request: AskRequest) -> StreamingResponse:
    async def event_stream():
        session_id = app.state.store.ensure_session(request.session_id, request.question)
        app.state.store.add_message(session_id, "user", request.question)
        memory = app.state.store.get_memory(session_id)
        planned_question = apply_memory_context(request.question, memory)
        plan = plan_question(planned_question)
        result = app.state.graph.answer_plan(plan)
        structured_answer = await compose_structured_answer(app.state.settings, request.question, result, memory)
        answer = structured_answer["display_text"]
        structured = {"intent": plan.intent, "result": result, "answer_structured": structured_answer}

        yield sse("session", {"session_id": session_id, "memory": memory})
        yield sse("structure", structured)
        yield sse("answer", structured_answer)
        for chunk in chunk_text(answer):
            yield sse("token", {"text": chunk})
        app.state.store.add_message(
            session_id,
            "assistant",
            answer,
            structured_json=json.dumps(structured, ensure_ascii=False),
        )
        updated_memory = app.state.store.update_memory(session_id)
        yield sse("done", {"session_id": session_id, "memory": updated_memory})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


def sse(event: str, payload: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def chunk_text(text: str, size: int = 18):
    for index in range(0, len(text), size):
        yield text[index : index + size]
