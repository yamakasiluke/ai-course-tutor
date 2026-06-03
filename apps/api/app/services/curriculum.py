from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.models.schemas import RetrievedSource, Subject


@dataclass(frozen=True)
class CurriculumChunk:
    title: str
    text: str
    source_type: str = "curriculum"


class CurriculumRetriever:
    """Small local retriever; uses LlamaIndex for chunking when available."""

    def __init__(self, curriculum_dir: Path) -> None:
        self.curriculum_dir = curriculum_dir
        self._chunks: list[CurriculumChunk] | None = None

    def add_admin_content(self, title: str, text: str) -> int:
        chunks = self._split_text(title, text, source_type="admin_upload")
        existing = self._load_chunks()
        existing.extend(chunks)
        self._chunks = existing
        return len(chunks)

    def retrieve(self, query: str, subject: Subject, limit: int = 4) -> list[RetrievedSource]:
        chunks = self._load_chunks()
        terms = self._terms(f"{subject.value} {query}")
        scored: list[tuple[float, CurriculumChunk]] = []

        for chunk in chunks:
            haystack = f"{chunk.title} {chunk.text}".lower()
            overlap = sum(1 for term in terms if term in haystack)
            subject_boost = 1.5 if subject.value.replace("_", " ") in haystack else 0
            score = overlap + subject_boost
            if score > 0:
                scored.append((score, chunk))

        if not scored:
            scored = [(0.1, chunk) for chunk in chunks[:limit]]

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            RetrievedSource(
                title=chunk.title,
                snippet=chunk.text[:420],
                source_type=chunk.source_type,  # type: ignore[arg-type]
                score=round(score, 2),
            )
            for score, chunk in scored[:limit]
        ]

    def _load_chunks(self) -> list[CurriculumChunk]:
        if self._chunks is not None:
            return self._chunks

        chunks: list[CurriculumChunk] = []
        for path in sorted(self.curriculum_dir.glob("*.md")):
            chunks.extend(self._split_text(path.stem.replace("_", " ").title(), path.read_text()))

        self._chunks = chunks or [
            CurriculumChunk(
                title="Learning Strategy",
                text=(
                    "Good tutoring starts by finding what the learner already knows, then "
                    "giving one small next step, checking understanding, and practicing again."
                ),
            )
        ]
        return self._chunks

    def _split_text(
        self,
        title: str,
        text: str,
        source_type: str = "curriculum",
    ) -> list[CurriculumChunk]:
        try:
            from llama_index.core.node_parser import SentenceSplitter

            splitter = SentenceSplitter(chunk_size=420, chunk_overlap=40)
            parts = splitter.split_text(text)
        except Exception:
            paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
            parts = paragraphs or [text.strip()]

        return [
            CurriculumChunk(title=title, text=part.strip(), source_type=source_type)
            for part in parts
            if part.strip()
        ]

    @staticmethod
    def _terms(text: str) -> set[str]:
        stop_words = {
            "the",
            "and",
            "for",
            "with",
            "that",
            "this",
            "from",
            "what",
            "how",
            "why",
            "are",
            "you",
            "can",
            "please",
        }
        return {
            token.strip(".,?!:;()[]{}\"'").lower()
            for token in text.split()
            if len(token.strip(".,?!:;()[]{}\"'")) > 2
            and token.strip(".,?!:;()[]{}\"'").lower() not in stop_words
        }
