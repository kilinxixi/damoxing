from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LegalChunk:
    source_id: str
    title: str
    document_type: str
    issuer: str
    article: str
    source_url: str
    checked_on: str
    text: str

    @property
    def citation(self) -> str:
        return f"《{self.title}》{self.article}"
