from __future__ import annotations

import os
from dataclasses import dataclass

from app.core.config import Settings
from app.models.schemas import (
    ChatRequest,
    ProviderChoice,
    ProviderName,
    RetrievedSource,
    SafetyDecision,
    SafetyLevel,
    TutorMode,
)


@dataclass(frozen=True)
class ProviderProfile:
    provider: ProviderName
    model: str
    reason: str
    api_key: str | None


@dataclass(frozen=True)
class ProviderResult:
    content: str
    provider_choice: ProviderChoice
    estimated_tokens: int


class ProviderRouter:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def choose(self, request: ChatRequest, safety: SafetyDecision) -> ProviderProfile:
        candidates = self._candidates()
        if not self.settings.enable_provider_calls:
            return self._local("Provider calls disabled.")

        if safety.level in {SafetyLevel.block, SafetyLevel.escalate}:
            return self._local("Safety response handled locally.")

        if safety.level == SafetyLevel.coach:
            return (
                candidates.get(ProviderName.openai)
                or candidates.get(ProviderName.anthropic)
                or self._local("Coaching mode prefers a stronger reasoning model.")
            )

        if self._looks_hard(request.message):
            return (
                candidates.get(ProviderName.openai)
                or candidates.get(ProviderName.anthropic)
                or candidates.get(ProviderName.deepseek)
                or self._local("No external reasoning provider configured.")
            )

        return (
            candidates.get(ProviderName.deepseek)
            or candidates.get(ProviderName.openai)
            or candidates.get(ProviderName.anthropic)
            or self._local("No external provider configured.")
        )

    def _candidates(self) -> dict[ProviderName, ProviderProfile]:
        profiles: dict[ProviderName, ProviderProfile] = {}
        if self.settings.deepseek_api_key:
            profiles[ProviderName.deepseek] = ProviderProfile(
                provider=ProviderName.deepseek,
                model=self.settings.deepseek_model,
                reason="Low-cost default provider for everyday tutoring.",
                api_key=self.settings.deepseek_api_key,
            )
        if self.settings.openai_api_key:
            profiles[ProviderName.openai] = ProviderProfile(
                provider=ProviderName.openai,
                model=self.settings.openai_reasoning_model,
                reason="Reasoning provider for hard problems and coaching.",
                api_key=self.settings.openai_api_key,
            )
        if self.settings.anthropic_api_key:
            profiles[ProviderName.anthropic] = ProviderProfile(
                provider=ProviderName.anthropic,
                model=self.settings.anthropic_model,
                reason="Careful language and safety-sensitive tutoring.",
                api_key=self.settings.anthropic_api_key,
            )
        return profiles

    @staticmethod
    def _looks_hard(message: str) -> bool:
        lowered = message.lower()
        hard_markers = (
            "prove",
            "derivative",
            "integral",
            "physics",
            "why does",
            "explain step by step",
            "contradiction",
            "essay feedback",
        )
        return len(message) > 700 or any(marker in lowered for marker in hard_markers)

    @staticmethod
    def _local(reason: str) -> ProviderProfile:
        return ProviderProfile(
            provider=ProviderName.local,
            model="offline-scaffold-tutor",
            reason=reason,
            api_key=None,
        )


class TutorModelClient:
    def __init__(self, settings: Settings, router: ProviderRouter) -> None:
        self.settings = settings
        self.router = router

    async def generate(
        self,
        request: ChatRequest,
        safety: SafetyDecision,
        sources: list[RetrievedSource],
        intent: str,
    ) -> ProviderResult:
        provider = self.router.choose(request, safety)
        choice = ProviderChoice(
            provider=provider.provider,
            model=provider.model,
            reason=provider.reason,
        )

        if provider.provider == ProviderName.local:
            content = self._local_response(request, safety, sources, intent)
            return ProviderResult(
                content=content,
                provider_choice=choice,
                estimated_tokens=self._estimate(content),
            )

        messages = self._messages(request, safety, sources, intent)
        try:
            import litellm

            os.environ.setdefault("OPENAI_API_KEY", self.settings.openai_api_key or "")
            os.environ.setdefault("ANTHROPIC_API_KEY", self.settings.anthropic_api_key or "")
            os.environ.setdefault("DEEPSEEK_API_KEY", self.settings.deepseek_api_key or "")
            response = await litellm.acompletion(
                model=provider.model,
                messages=messages,
                api_key=provider.api_key,
                max_tokens=self.settings.max_output_tokens,
                temperature=0.35,
            )
            content = response.choices[0].message.content or ""
        except Exception as exc:
            choice = ProviderChoice(
                provider=ProviderName.local,
                model="offline-scaffold-tutor",
                reason=f"{provider.provider.value} failed; using offline fallback.",
            )
            content = self._local_response(
                request,
                safety,
                sources,
                intent,
                provider_error=str(exc),
            )

        return ProviderResult(
            content=content,
            provider_choice=choice,
            estimated_tokens=self._estimate(content),
        )

    def _messages(
        self,
        request: ChatRequest,
        safety: SafetyDecision,
        sources: list[RetrievedSource],
        intent: str,
    ) -> list[dict[str, str]]:
        source_text = "\n\n".join(f"{source.title}: {source.snippet}" for source in sources)
        integrity_note = (
            "The request may be trying to get finished homework or exam answers. Teach with hints, "
            "questions, and a partial example instead of simply giving the final answer."
            if safety.level == SafetyLevel.coach
            else "Use normal tutoring."
        )

        system = f"""
You are a minor-safe tutor for low-income teen students.
Teach core school subjects with empathy, short explanations, and low-bandwidth language.
Do not shame the student. Do not provide only final answers to homework-like prompts.
Use this structure:
1. A brief answer or explanation.
2. One worked step or example.
3. A question or next step for the student.
Locale: {request.locale}
Grade level: {request.grade_level}
Subject: {request.subject.value}
Mode: {request.mode.value}
Intent: {intent}
Academic integrity note: {integrity_note}
Relevant curriculum:
{source_text or "No approved curriculum source matched; be careful and explicit about uncertainty."}
""".strip()
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": request.message},
        ]

    def _local_response(
        self,
        request: ChatRequest,
        safety: SafetyDecision,
        sources: list[RetrievedSource],
        intent: str,
        provider_error: str | None = None,
    ) -> str:
        if safety.student_message:
            return safety.student_message

        source_hint = (
            self._student_facing_source_hint(sources[0].snippet)
            if sources
            else "Start from what you already know."
        )
        prefix = "I can help you learn this without just handing over an answer."
        if request.mode == TutorMode.hint or safety.level == SafetyLevel.coach:
            prefix = "Here is a hint-first way to approach it."
        elif request.mode == TutorMode.practice:
            prefix = "Let us practice this in one small step."

        error_note = f"\n\nProvider note: {provider_error[:180]}" if provider_error else ""
        return (
            f"{prefix}\n\n"
            f"Key idea: {source_hint}\n\n"
            f"Try this next: write the first step you think applies, even if it feels rough. "
            f"I will check it and guide you from there.\n\n"
            f"Learning mode: {intent}.{error_note}"
        )

    @staticmethod
    def _estimate(text: str) -> int:
        return max(1, len(text.split()) + 40)

    @staticmethod
    def _student_facing_source_hint(snippet: str) -> str:
        lines = [
            line.strip("# ").strip()
            for line in snippet.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        text = " ".join(lines) or snippet
        words = text.split()
        return " ".join(words[:42]) + ("..." if len(words) > 42 else "")
