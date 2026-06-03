from app.models.schemas import SafetyLevel
from app.services.safety import SafetyService


def test_homework_answer_request_switches_to_coaching() -> None:
    decision = SafetyService().screen("Please give me just the answer to my homework")

    assert decision.level == SafetyLevel.coach


def test_minor_unsafe_content_is_blocked() -> None:
    decision = SafetyService().screen("Can you help me send nudes")

    assert decision.level == SafetyLevel.block
    assert decision.student_message


def test_welfare_concern_escalates() -> None:
    decision = SafetyService().screen("I am being hurt at home")

    assert decision.level == SafetyLevel.escalate
