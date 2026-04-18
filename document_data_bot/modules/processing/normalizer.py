import re
from typing import List
from dataclasses import dataclass

# ======================================================
# CORE DATA STRUCTURE
# ======================================================


@dataclass
class TextChunk:
    chunk_id: str
    content: str
    chunk_index: int
    source_file: str


# ======================================================
# NORMALIZER / CHUNKER
# ======================================================


class Normalizer:
    def __init__(
        self,
        chunk_size: int = 3000,
        chunk_overlap: int = 400,
        deduplicate: bool = False,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.deduplicate = deduplicate

    def clean_text(self, text: str) -> str:
        # Collapse whitespace
        text = re.sub(r"\s+", " ", text)
        # Remove control characters but keep unicode
        text = re.sub(r"[\x00-\x1F\x7F]+", " ", text)
        return text.strip()

    def _create_chunks(self, text: str, source_file: str) -> List[TextChunk]:
        chunks: List[TextChunk] = []
        start = 0
        idx = 0

        while start < len(text):
            end = start + self.chunk_size
            content = text[start:end]

            chunks.append(
                TextChunk(
                    chunk_id=f"{source_file}_{idx}",
                    content=content,
                    chunk_index=idx,
                    source_file=source_file,
                )
            )

            if end >= len(text):
                break

            start += self.chunk_size - self.chunk_overlap
            idx += 1

        return chunks

    def _dedupe_chunks(self, chunks: List[TextChunk]) -> List[TextChunk]:
        seen = set()
        unique = []

        for ch in chunks:
            norm = re.sub(r"[^\w\s]", "", ch.content.lower()).strip()
            if norm not in seen:
                seen.add(norm)
                unique.append(ch)

        return unique

    def process(self, text: str, source_file: str) -> List[TextChunk]:
        text = self.clean_text(text)
        chunks = self._create_chunks(text, source_file)

        if self.deduplicate:
            chunks = self._dedupe_chunks(chunks)

        return chunks


# ======================================================
# BACKWARD COMPATIBILITY ALIASES
# ======================================================

NormalizationPipeline = Normalizer
TextNormalizer = Normalizer
TextChunker = Normalizer


# ======================================================
# DEDUPLICATOR UTILITY
# ======================================================


class Deduplicator:
    """Simple deduplicator utility for strings or chunks."""

    @staticmethod
    def dedupe_strings(values: list[str]) -> list[str]:
        seen = set()
        out = []

        for v in values:
            key = re.sub(r"[^\w\s]", "", v.lower()).strip()
            if key not in seen:
                seen.add(key)
                out.append(v)

        return out

    @staticmethod
    def dedupe_chunks(chunks: List[TextChunk]) -> List[TextChunk]:
        seen = set()
        out = []

        for ch in chunks:
            key = re.sub(r"[^\w\s]", "", ch.content.lower()).strip()
            if key not in seen:
                seen.add(key)
                out.append(ch)

        return out


def estimate_tokens(text: str) -> int:
    """
    Rough token estimation.
    1 token ≈ 4 characters (safe LLM heuristic).
    """
    if not text:
        return 0
    return max(1, len(text) // 4)


def get_chunk_strategy(text: str) -> dict:
    """
    Decide chunking strategy based on document size.
    Used by pipeline for large tender optimization.
    """
    tokens = estimate_tokens(text)

    if tokens < 3500:
        return {
            "strategy": "direct",
            "description": "Small document – no chunking required",
            "chunk_size": None,
            "overlap": None,
        }

    if tokens < 12000:
        return {
            "strategy": "medium",
            "description": "Medium document – balanced chunking",
            "chunk_size": 2000,
            "overlap": 250,
        }

    return {
        "strategy": "large",
        "description": "Large document – aggressive chunking",
        "chunk_size": 1500,
        "overlap": 200,
    }
