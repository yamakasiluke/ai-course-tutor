from __future__ import annotations

import json

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.core.config import get_settings
from app.models.schemas import (
    AdminContentResponse,
    ChatRequest,
    GradeRequest,
    GradingResult,
    PracticeRequest,
    PracticeResponse,
    ProgressSnapshot,
)
from app.services.curriculum import CurriculumRetriever
from app.services.progress import ProgressStore
from app.services.providers import ProviderRouter, TutorModelClient
from app.services.safety import SafetyService
from app.services.tutor_graph import TutorOrchestrator

router = APIRouter()
settings = get_settings()
curriculum_file = File(...)
retriever = CurriculumRetriever(settings.curriculum_dir)
progress_store = ProgressStore(settings)
orchestrator = TutorOrchestrator(
    safety=SafetyService(),
    retriever=retriever,
    model_client=TutorModelClient(settings, ProviderRouter(settings)),
    progress=progress_store,
)


def sse(event: str, data: object) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "env": settings.app_env}


@router.post("/api/chat")
async def chat(request: ChatRequest) -> StreamingResponse:
    if len(request.message) > settings.max_input_chars:
        raise HTTPException(status_code=413, detail="Message is too long for this tutor.")

    async def events():
        async for event in orchestrator.stream_chat(request):
            yield sse(event["event"], event["data"])

    return StreamingResponse(events(), media_type="text/event-stream")


@router.post("/api/practice", response_model=PracticeResponse)
async def practice(request: PracticeRequest) -> PracticeResponse:
    return orchestrator.practice(request)


@router.post("/api/grade", response_model=GradingResult)
async def grade(request: GradeRequest) -> GradingResult:
    return orchestrator.grade(
        question=request.question,
        student_answer=request.student_answer,
        rubric=request.rubric,
    )


@router.get("/api/progress/{student_id}", response_model=ProgressSnapshot)
async def progress(student_id: str) -> ProgressSnapshot:
    return progress_store.snapshot(student_id)


@router.post("/api/admin/content", response_model=AdminContentResponse)
async def admin_content(title: str, file: UploadFile = curriculum_file) -> AdminContentResponse:
    raw = await file.read()
    if len(raw) > 2_000_000:
        raise HTTPException(
            status_code=413,
            detail="Curriculum file is too large for the MVP uploader.",
        )
    text = raw.decode("utf-8", errors="ignore")
    resolved_title = title or file.filename or "Uploaded curriculum"
    chunks = retriever.add_admin_content(title=resolved_title, text=text)
    return AdminContentResponse(title=resolved_title, stored=True, chunks_added=chunks)
