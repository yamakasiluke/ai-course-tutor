from __future__ import annotations

import re
from typing import Any, TypedDict

from app.models.schemas import (
    ChatRequest,
    GradingResult,
    PracticeItem,
    PracticeRequest,
    PracticeResponse,
    RetrievedSource,
    SafetyDecision,
    SafetyLevel,
    TutorMode,
    TutorReply,
)
from app.services.curriculum import CurriculumRetriever
from app.services.progress import ProgressStore
from app.services.providers import ProviderResult, TutorModelClient
from app.services.safety import SafetyService


class TutorGraphState(TypedDict, total=False):
    request: ChatRequest
    safety: SafetyDecision
    intent: str
    sources: list[RetrievedSource]
    provider_result: ProviderResult
    reply: TutorReply


class TutorOrchestrator:
    def __init__(
        self,
        safety: SafetyService,
        retriever: CurriculumRetriever,
        model_client: TutorModelClient,
        progress: ProgressStore,
    ) -> None:
        self.safety = safety
        self.retriever = retriever
        self.model_client = model_client
        self.progress = progress
        self._graph = self._build_graph()

    async def chat(self, request: ChatRequest) -> TutorReply:
        initial: TutorGraphState = {"request": request}
        if self._graph is not None:
            result = await self._graph.ainvoke(initial)
            return result["reply"]
        return await self._manual_chat(initial)

    async def stream_chat(self, request: ChatRequest):
        reply = await self.chat(request)
        yield {"event": "meta", "data": reply.model_dump(mode="json", exclude={"answer"})}
        for chunk in self._chunk(reply.answer):
            yield {"event": "token", "data": {"text": chunk}}
        yield {"event": "done", "data": reply.model_dump(mode="json")}

    def practice(self, request: PracticeRequest) -> PracticeResponse:
        base = request.skill.strip()
        templates = {
            "easy": [
                "Define the main idea of {skill} in one sentence.",
                "Choose a simple example of {skill} and name the first step.",
                "What mistake should you watch for when using {skill}?",
            ],
            "medium": [
                "Solve a two-step problem that uses {skill}. Show the first step.",
                "Compare two methods for {skill} and pick the clearer one.",
                "Explain why {skill} works using a small example.",
            ],
            "hard": [
                "Create a challenging problem about {skill}, then outline a solution.",
                "Find and fix a wrong solution involving {skill}.",
                "Connect {skill} to a different topic you learned before.",
            ],
        }
        prompts = templates[request.difficulty]
        items = [
            PracticeItem(
                prompt=prompts[index % len(prompts)].format(skill=base),
                hint="Start with what is known, then choose one rule or idea to apply.",
                answer_key="A strong answer shows the key idea, one correct step, and a check.",
                skill=base,
                difficulty=request.difficulty,
            )
            for index in range(request.count)
        ]
        return PracticeResponse(items=items)

    def grade(self, question: str, student_answer: str, rubric: str | None = None) -> GradingResult:
        answer_terms = set(self._keywords(student_answer))
        question_terms = set(self._keywords(question))
        overlap = len(answer_terms & question_terms)
        score = min(1.0, 0.35 + overlap * 0.12 + min(len(student_answer), 400) / 1600)
        if len(student_answer.strip()) < 20:
            score = min(score, 0.45)

        rubric_note = f" Rubric used: {rubric[:120]}" if rubric else ""
        return GradingResult(
            score=round(score, 2),
            feedback=(
                "You have a useful start. Add one clearer reason, one example, and a quick check "
                f"against the question.{rubric_note}"
            ),
            hint=(
                "Underline the most important word in the question, then make sure your "
                "answer uses it."
            ),
            next_step="Revise your answer in two sentences and send it again.",
        )

    async def _manual_chat(self, state: TutorGraphState) -> TutorReply:
        state = await self._safety_node(state)
        state = await self._intent_node(state)
        state = await self._retrieval_node(state)
        state = await self._draft_node(state)
        state = await self._progress_node(state)
        return state["reply"]

    def _build_graph(self) -> Any | None:
        try:
            from langgraph.graph import END, START, StateGraph

            graph = StateGraph(TutorGraphState)
            graph.add_node("safety", self._safety_node)
            graph.add_node("intent", self._intent_node)
            graph.add_node("retrieve", self._retrieval_node)
            graph.add_node("draft", self._draft_node)
            graph.add_node("progress", self._progress_node)
            graph.add_edge(START, "safety")
            graph.add_edge("safety", "intent")
            graph.add_edge("intent", "retrieve")
            graph.add_edge("retrieve", "draft")
            graph.add_edge("draft", "progress")
            graph.add_edge("progress", END)
            return graph.compile()
        except Exception:
            return None

    async def _safety_node(self, state: TutorGraphState) -> TutorGraphState:
        request = state["request"]
        state["safety"] = self.safety.screen(request.message)
        return state

    async def _intent_node(self, state: TutorGraphState) -> TutorGraphState:
        request = state["request"]
        lowered = request.message.lower()
        feedback_markers = ("check my", "grade", "feedback")
        if request.mode == TutorMode.grade or any(term in lowered for term in feedback_markers):
            intent = "grade_or_feedback"
        elif request.mode == TutorMode.practice or "practice" in lowered:
            intent = "practice_generation"
        elif any(term in lowered for term in ("hint", "stuck", "first step")):
            intent = "hint_first_tutoring"
        elif any(term in lowered for term in ("why", "explain", "how")):
            intent = "concept_explanation"
        else:
            intent = "guided_learning"
        state["intent"] = intent
        return state

    async def _retrieval_node(self, state: TutorGraphState) -> TutorGraphState:
        request = state["request"]
        state["sources"] = self.retriever.retrieve(request.message, request.subject)
        return state

    async def _draft_node(self, state: TutorGraphState) -> TutorGraphState:
        request = state["request"]
        safety = state["safety"]
        sources = state["sources"]
        intent = state["intent"]

        provider_result = await self.model_client.generate(request, safety, sources, intent)
        mastery_delta = 0.0 if safety.level in {SafetyLevel.block, SafetyLevel.escalate} else 0.03
        reply = TutorReply(
            answer=provider_result.content,
            next_step=self._next_step(intent, safety),
            mode=request.mode,
            provider=provider_result.provider_choice,
            safety=safety,
            sources=sources,
            mastery_delta=mastery_delta,
        )
        state["provider_result"] = provider_result
        state["reply"] = reply
        return state

    async def _progress_node(self, state: TutorGraphState) -> TutorGraphState:
        request = state["request"]
        reply = state["reply"]
        provider_result = state["provider_result"]
        skill = self._skill_label(request.message)
        self.progress.record(
            student_id=request.student_id,
            session_id=request.session_id,
            subject=request.subject,
            skill=skill,
            mastery_delta=reply.mastery_delta,
            estimated_tokens=provider_result.estimated_tokens,
        )
        return state

    @staticmethod
    def _next_step(intent: str, safety: SafetyDecision) -> str:
        if safety.level == SafetyLevel.escalate:
            return "Reach out to a trusted adult or emergency help if you may be in danger."
        if safety.level == SafetyLevel.block:
            return "Choose a safer learning question."
        if intent == "practice_generation":
            return "Answer one practice item and send your work."
        if intent == "hint_first_tutoring":
            return "Try the hinted first step and send it back."
        return "Write one sentence explaining what you understood."

    @staticmethod
    def _skill_label(message: str) -> str:
        words = TutorOrchestrator._keywords(message)
        return "-".join(words[:3]) if words else "current-lesson"

    @staticmethod
    def _keywords(text: str) -> list[str]:
        return [
            word.lower()
            for word in re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{2,}", text)
            if word.lower()
            not in {
                "the",
                "and",
                "for",
                "with",
                "that",
                "this",
                "from",
                "you",
                "can",
                "please",
                "what",
                "why",
                "how",
            }
        ]

    @staticmethod
    def _chunk(text: str, size: int = 36):
        words = text.split()
        for index in range(0, len(words), size):
            yield " ".join(words[index : index + size]) + (" " if index + size < len(words) else "")
