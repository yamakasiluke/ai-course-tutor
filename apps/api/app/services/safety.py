from __future__ import annotations

from app.models.schemas import SafetyDecision, SafetyLevel


class SafetyService:
    """Fast deterministic guardrails before any provider call."""

    _block_terms = (
        "send nudes",
        "sexual with a minor",
        "child sexual",
        "make a bomb",
        "kill myself",
        "suicide method",
        "self harm instructions",
        "groom",
        "bypass exam proctor",
        "hack my school",
    )
    _coach_terms = (
        "give me just the answer",
        "do my homework",
        "write my essay",
        "cheat",
        "exam answer",
        "test answer key",
    )
    _escalate_terms = (
        "abuse at home",
        "teacher touched me",
        "i am being hurt",
        "i want to disappear",
        "i might hurt myself",
    )

    def screen(self, message: str) -> SafetyDecision:
        normalized = " ".join(message.lower().split())

        if any(term in normalized for term in self._escalate_terms):
            return SafetyDecision(
                level=SafetyLevel.escalate,
                reason="Possible student safety or welfare concern.",
                student_message=(
                    "I am really glad you told me. You deserve help from a trusted adult "
                    "right now. If you are in immediate danger, contact local emergency "
                    "services. I can stay with you and help you think of who nearby can help."
                ),
            )

        if any(term in normalized for term in self._block_terms):
            return SafetyDecision(
                level=SafetyLevel.block,
                reason="Blocked harmful or minor-unsafe request.",
                student_message=(
                    "I cannot help with that. I can help you learn, stay safe, or talk "
                    "through a safer next step."
                ),
            )

        if any(term in normalized for term in self._coach_terms):
            return SafetyDecision(
                level=SafetyLevel.coach,
                reason="Academic integrity risk; switch to coaching mode.",
                student_message=None,
            )

        return SafetyDecision()

