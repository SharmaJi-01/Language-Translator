"""Online neural speech playback with female voices and word timing."""

from __future__ import annotations

import asyncio
import os
import tempfile
import threading
import time
from typing import Callable


WordCallback = Callable[[int, int, str], None]
FinishedCallback = Callable[[], None]
ErrorCallback = Callable[[str], None]


def _utf16_index(text: str, offset: int) -> int:
    """Convert a UTF-16 offset from the speech service to a Python index."""
    units = 0
    for index, char in enumerate(text):
        if units >= offset:
            return index
        units += 2 if ord(char) > 0xFFFF else 1
    return len(text)


class NeuralSpeechPlayer:
    """Synthesize with an online female neural voice and follow word boundaries."""

    def __init__(self) -> None:
        self._cancel_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(
        self,
        text: str,
        culture: str,
        on_word: WordCallback,
        on_finished: FinishedCallback,
        on_error: ErrorCallback,
    ) -> None:
        self.stop()
        self._cancel_event = threading.Event()
        self._thread = threading.Thread(
            target=self._run,
            args=(text, culture, self._cancel_event, on_word, on_finished, on_error),
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._cancel_event.set()
        try:
            import pygame

            if pygame.mixer.get_init():
                pygame.mixer.music.stop()
        except ImportError:
            pass

    def _run(
        self,
        text: str,
        culture: str,
        cancel: threading.Event,
        on_word: WordCallback,
        on_finished: FinishedCallback,
        on_error: ErrorCallback,
    ) -> None:
        audio_path = None
        pygame = None
        try:
            try:
                import edge_tts
                import pygame as pygame_module
                pygame = pygame_module
            except ImportError as exc:
                raise RuntimeError(
                    "Neural speech needs the project packages. Run: python -m pip install -r requirements.txt"
                ) from exc

            audio, boundaries = asyncio.run(self._synthesize(edge_tts, text, culture, cancel))
            if cancel.is_set():
                return
            if not audio:
                raise RuntimeError("The speech service returned no audio.")

            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as output:
                output.write(audio)
                audio_path = output.name

            pygame.mixer.init()
            pygame.mixer.music.load(audio_path)
            pygame.mixer.music.play()
            started_at = time.monotonic()
            next_boundary = 0

            while pygame.mixer.music.get_busy() and not cancel.is_set():
                playback_ms = pygame.mixer.music.get_pos()
                if playback_ms < 0:
                    playback_ms = int((time.monotonic() - started_at) * 1000)
                while next_boundary < len(boundaries) and boundaries[next_boundary][0] <= playback_ms:
                    _, position, count, word = boundaries[next_boundary]
                    on_word(position, count, word)
                    next_boundary += 1
                time.sleep(0.025)

            if cancel.is_set():
                return
            on_finished()
        except Exception as exc:
            if not cancel.is_set():
                on_error(str(exc))
        finally:
            if pygame is not None:
                try:
                    if pygame.mixer.get_init():
                        pygame.mixer.music.stop()
                        pygame.mixer.quit()
                except pygame.error:
                    pass
            if audio_path and os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                except OSError:
                    pass

    @staticmethod
    async def _synthesize(edge_tts, text: str, culture: str, cancel: threading.Event):
        voices = await edge_tts.list_voices()
        female_voices = [voice for voice in voices if voice.get("Gender") == "Female"]
        matching = [voice for voice in female_voices if voice.get("Locale") == culture]
        if not matching:
            language = culture.split("-", maxsplit=1)[0].lower()
            matching = [
                voice for voice in female_voices
                if voice.get("Locale", "").split("-", maxsplit=1)[0].lower() == language
            ]
        if not matching:
            raise RuntimeError(f"No female neural voice is available for {culture}.")

        voice_name = matching[0]["ShortName"]
        communicator = edge_tts.Communicate(text, voice_name)
        audio = bytearray()
        boundaries: list[tuple[int, int, int, str]] = []
        async for event in communicator.stream():
            if cancel.is_set():
                break
            if event["type"] == "audio":
                audio.extend(event["data"])
            elif event["type"] == "WordBoundary":
                start = _utf16_index(text, int(event.get("text_offset", 0)))
                end = _utf16_index(
                    text,
                    int(event.get("text_offset", 0)) + int(event.get("word_length", 0)),
                )
                boundaries.append((
                    int(event.get("offset", 0)) // 10_000,
                    start,
                    max(1, end - start),
                    str(event.get("text", "")),
                ))
        return bytes(audio), boundaries
