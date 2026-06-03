from app.core.config import Settings
from app.models.schemas import ChatRequest, SafetyDecision, SafetyLevel, Subject
from app.services.providers import ProviderName, ProviderRouter


def test_router_uses_local_without_keys() -> None:
    router = ProviderRouter(Settings(enable_provider_calls=True))
    request = ChatRequest(
        student_id="s1",
        session_id="a",
        message="Explain fractions",
        subject=Subject.math,
    )

    choice = router.choose(request, SafetyDecision())

    assert choice.provider == ProviderName.local


def test_router_prefers_deepseek_for_simple_tutoring() -> None:
    router = ProviderRouter(
        Settings(
            deepseek_api_key="key",
            openai_api_key="key",
            anthropic_api_key="key",
            enable_provider_calls=True,
        )
    )
    request = ChatRequest(
        student_id="s1",
        session_id="a",
        message="Help me understand fractions",
        subject=Subject.math,
    )

    choice = router.choose(request, SafetyDecision())

    assert choice.provider == ProviderName.deepseek


def test_router_keeps_blocked_content_local() -> None:
    router = ProviderRouter(Settings(openai_api_key="key", enable_provider_calls=True))
    request = ChatRequest(
        student_id="s1",
        session_id="a",
        message="unsafe",
        subject=Subject.general,
    )

    choice = router.choose(request, SafetyDecision(level=SafetyLevel.block))

    assert choice.provider == ProviderName.local
