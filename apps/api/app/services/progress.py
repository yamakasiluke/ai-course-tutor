from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from app.core.config import Settings
from app.models.schemas import ProgressSnapshot, Subject


@dataclass
class StudentProgress:
    sessions: set[str] = field(default_factory=set)
    messages: int = 0
    mastery: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    daily_tokens_used: int = 0


class ProgressStore:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._students: dict[str, StudentProgress] = defaultdict(StudentProgress)

    def record(
        self,
        student_id: str,
        session_id: str,
        subject: Subject,
        skill: str,
        mastery_delta: float,
        estimated_tokens: int,
    ) -> ProgressSnapshot:
        progress = self._students[student_id]
        progress.sessions.add(session_id)
        progress.messages += 1
        progress.daily_tokens_used += max(0, estimated_tokens)
        key = f"{subject.value}:{skill}"
        progress.mastery[key] = min(1.0, max(0.0, progress.mastery[key] + mastery_delta))
        return self.snapshot(student_id)

    def snapshot(self, student_id: str) -> ProgressSnapshot:
        progress = self._students[student_id]
        mastery = dict(progress.mastery)
        weak = [key for key, value in sorted(mastery.items(), key=lambda item: item[1])[:3]]
        if not weak:
            weak = ["math:fractions", "english:claim-evidence", "study_skills:spaced-review"]

        return ProgressSnapshot(
            student_id=student_id,
            sessions=len(progress.sessions),
            messages=progress.messages,
            mastery=mastery,
            weak_skills=weak,
            next_lessons=[
                "Try one short practice question.",
                "Explain the idea back in your own words.",
                "Review this again tomorrow for spaced practice.",
            ],
            daily_tokens_used=progress.daily_tokens_used,
            daily_token_budget=self.settings.daily_token_budget_per_student,
        )

