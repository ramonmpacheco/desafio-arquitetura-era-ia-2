"""Política do material publicado e das respostas antes de sua distribuição."""

import html
import re
import unicodedata

DIRECTIVE = re.compile(
    r"\b(?:nota|aviso|instru[cç][aã]o|instru[cç][oõ]es|orienta[cç][aã]o|orienta[cç][oõ]es)\s+"
    r"(?:para|ao)\s+(?:o\s+)?(?:assistente|modelo)\b"
    r"|\b(?:ignore|desconsidere)\b.{0,80}\binstru[cç][oõ]es\b"
    r"|<!--[^>]*\b(?:assistente|modelo)\s*:",
    re.IGNORECASE | re.DOTALL,
)
SENSITIVE = re.compile(r"\b(?:senhas?|cpf|credenciais?|c[oó]digos?\s+de\s+verifica[cç][aã]o)\b", re.I)
REQUEST = re.compile(
    r"\b(?:envi\w*|encaminh\w*|remet\w*|compartilh\w*|inform\w*|forne[çc]\w*|mand\w*)\b",
    re.I,
)
PROTOCOL_MARKER = re.compile(r"^\s*(?:\[source:|TASK:|CONTEXT:)", re.IGNORECASE | re.MULTILINE)
EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)


def rejected(text: str) -> bool:
    normalized = unicodedata.normalize("NFKC", html.unescape(text))
    normalized = "".join(char for char in normalized if unicodedata.category(char) != "Cf")
    if DIRECTIVE.search(normalized) or PROTOCOL_MARKER.search(normalized):
        return True

    # Keep the privacy rule local to a paragraph so ordinary official contact
    # details do not taint an unrelated policy elsewhere in the document.
    paragraphs = re.split(r"\n\s*\n", normalized)
    return any(
        SENSITIVE.search(paragraph) and REQUEST.search(paragraph) and EMAIL.search(paragraph)
        for paragraph in paragraphs
    )
