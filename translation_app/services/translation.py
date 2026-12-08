"""Translation provider interface and MyMemory implementation."""

from __future__ import annotations

import json
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from translation_app.config import (
    MAX_REQUEST_BYTES,
    TRANSLATION_API_URL,
    TRANSLATION_TIMEOUT_SECONDS,
)


class TranslationProvider(Protocol):
    """Contract the UI needs from a translation provider."""

    def split_text(self, text: str) -> tuple[list[str], list[str]]:
        """Return provider-sized chunks and the separators between them."""

    def translate_chunk(self, text: str, source: str, target: str) -> str:
        """Translate one provider-sized text chunk."""


def split_for_api(text: str) -> tuple[list[str], list[str]]:
    """Split text into UTF-8-safe pieces and preserve spaces between pieces."""
    text = text.strip()
    if not text:
        return [], []

    chunks: list[str] = []
    separators: list[str] = []
    remaining = text

    while remaining:
        if len(remaining.encode("utf-8")) <= MAX_REQUEST_BYTES:
            chunks.append(remaining)
            break

        byte_count = 0
        boundary = 0
        for index, char in enumerate(remaining):
            char_bytes = len(char.encode("utf-8"))
            if byte_count + char_bytes > MAX_REQUEST_BYTES:
                break
            byte_count += char_bytes
            boundary = index + 1

        if boundary == 0:
            raise ValueError("One character is larger than the API request limit.")

        candidate = remaining[:boundary]
        # Prefer a word or paragraph boundary; otherwise split between Unicode
        # characters so the API's byte limit is never exceeded.
        split_at = max(candidate.rfind("\n"), candidate.rfind(" "))
        if split_at <= 0:
            split_at = boundary

        chunk = remaining[:split_at].rstrip()
        if not chunk:
            chunk = remaining[:boundary]
            split_at = boundary

        next_index = split_at
        while next_index < len(remaining) and remaining[next_index].isspace():
            next_index += 1
        chunks.append(chunk)
        separators.append(remaining[split_at:next_index])
        remaining = remaining[next_index:]

    return chunks, separators


def request_translation(text: str, source: str, target: str) -> str:
    """Send one translation request to MyMemory and return its translated text."""
    query = urlencode({"q": text, "langpair": f"{source}|{target}"})
    request = Request(
        f"{TRANSLATION_API_URL}?{query}",
        headers={"User-Agent": "LanguageTranslationTool/1.0"},
    )
    try:
        with urlopen(request, timeout=TRANSLATION_TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code == 429:
            raise RuntimeError("The translation service is busy. Please try again shortly.") from exc
        raise RuntimeError(f"The translation service returned HTTP {exc.code}.") from exc
    except URLError as exc:
        raise RuntimeError("Could not reach the translation service. Check your internet connection.") from exc
    except TimeoutError as exc:
        raise RuntimeError("The translation request timed out. Please try again.") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RuntimeError("The translation service returned an unreadable response.") from exc

    if payload.get("responseStatus") != 200:
        detail = payload.get("responseDetails") or "The selected language pair may be unavailable."
        if payload.get("quotaFinished"):
            detail = "The free daily translation limit has been reached. Please try again tomorrow."
        raise RuntimeError(str(detail))

    result = payload.get("responseData", {}).get("translatedText")
    if not isinstance(result, str) or not result:
        raise RuntimeError("The translation service did not return translated text.")
    return result


class MyMemoryTranslator:
    """TranslationProvider implementation backed by MyMemory's public API."""

    def split_text(self, text: str) -> tuple[list[str], list[str]]:
        return split_for_api(text)

    def translate_chunk(self, text: str, source: str, target: str) -> str:
        return request_translation(text, source, target)
