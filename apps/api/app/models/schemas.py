from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Subject(StrEnum):
    math = "math"
    science = "science"
    english = "english"
    study_skills = "study_skills"
    general = "general"


class TutorMode(StrEnum):
    learn = "learn"
    hint = "hint"
    practice = "practice"
    grade = "grade"


class ProviderName(StrEnum):
    local = "local"
    deepseek = "deepseek"
    openai = "openai"
    anthropic = "anthropic"


class SafetyLevel(StrEnum):
    allow = "allow"
    coach = "coach"
    block = "block"
    escalate = "escalate"


class ChatRequest(BaseModel):
    student_id: str = Field(min_length=1, max_length=80)
    session_id: str = Field(min_length=1, max_length=120)
    message: str = Field(min_length=1, max_length=4000)
    subject: Subject = Subject.general
    grade_level: str = Field(default="high_school", max_length=40)
    locale: str = Field(default="en", max_length=16)
    mode: TutorMode = TutorMode.learn
    attachment_ids: list[str] = Field(default_factory=list, max_length=4)

    @field_validator("student_id", "session_id")
    @classmethod
    def compact_identifier(cls, value: str) -> str:
        return value.strip()


class RetrievedSource(BaseModel):
    title: str
    snippet: str
    source_type: Literal["curriculum", "admin_upload", "memory"] = "curriculum"
    score: float = 0


class SafetyDecision(BaseModel):
    level: SafetyLevel = SafetyLevel.allow
    reason: str = "No safety issue detected."
    student_message: str | None = None


class ProviderChoice(BaseModel):
    provider: ProviderName
    model: str
    reason: str


class TutorReply(BaseModel):
    answer: str
    next_step: str
    mode: TutorMode
    provider: ProviderChoice
    safety: SafetyDecision
    sources: list[RetrievedSource] = Field(default_factory=list)
    mastery_delta: float = 0


class PracticeRequest(BaseModel):
    student_id: str = Field(min_length=1, max_length=80)
    subject: Subject = Subject.general
    skill: str = Field(default="current lesson", min_length=1, max_length=120)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    count: int = Field(default=3, ge=1, le=8)


class PracticeItem(BaseModel):
    prompt: str
    hint: str
    answer_key: str
    skill: str
    difficulty: str


class PracticeResponse(BaseModel):
    items: list[PracticeItem]


class GradeRequest(BaseModel):
    student_id: str = Field(min_length=1, max_length=80)
    subject: Subject = Subject.general
    question: str = Field(min_length=1, max_length=2000)
    student_answer: str = Field(min_length=1, max_length=2000)
    rubric: str | None = Field(default=None, max_length=2000)


class GradingResult(BaseModel):
    score: float = Field(ge=0, le=1)
    feedback: str
    hint: str
    next_step: str


class ProgressSnapshot(BaseModel):
    student_id: str
    sessions: int
    messages: int
    mastery: dict[str, float]
    weak_skills: list[str]
    next_lessons: list[str]
    daily_tokens_used: int
    daily_token_budget: int


class AdminContentResponse(BaseModel):
    title: str
    stored: bool
    chunks_added: int
