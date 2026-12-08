"""App settings, supported languages, and visual design tokens."""

APP_TITLE = "Sharmaji — Language Translator"
WINDOW_SIZE = "1180x820"
MIN_WINDOW_SIZE = (900, 680)

TRANSLATION_API_URL = "https://api.mymemory.translated.net/get"
MAX_REQUEST_BYTES = 500
TRANSLATION_TIMEOUT_SECONDS = 25

LANGUAGES = [
    ("English", "en"),
    ("Spanish", "es"),
    ("French", "fr"),
    ("German", "de"),
    ("Italian", "it"),
    ("Portuguese", "pt"),
    ("Russian", "ru"),
    ("Japanese", "ja"),
    ("Korean", "ko"),
    ("Chinese (Simplified)", "zh-CN"),
    ("Hindi", "hi"),
    ("Arabic", "ar"),
    ("Dutch", "nl"),
    ("Polish", "pl"),
    ("Turkish", "tr"),
    ("Swedish", "sv"),
    ("Ukrainian", "uk"),
    ("Indonesian", "id"),
    ("Vietnamese", "vi"),
    ("Thai", "th"),
]
LANGUAGE_CODES = {name: code for name, code in LANGUAGES}

# Windows Voice Typing language support, as listed by Microsoft.
VOICE_TYPING_LANGUAGES = {
    "English",
    "Spanish",
    "French",
    "German",
    "Italian",
    "Portuguese",
    "Russian",
    "Japanese",
    "Korean",
    "Chinese (Simplified)",
    "Hindi",
    "Dutch",
    "Polish",
    "Turkish",
    "Swedish",
    "Vietnamese",
    "Thai",
}

TTS_CULTURES = {
    "en": "en-US",
    "es": "es-ES",
    "fr": "fr-FR",
    "de": "de-DE",
    "it": "it-IT",
    "pt": "pt-BR",
    "ru": "ru-RU",
    "ja": "ja-JP",
    "ko": "ko-KR",
    "zh-CN": "zh-CN",
    "hi": "hi-IN",
    "ar": "ar-SA",
    "nl": "nl-NL",
    "pl": "pl-PL",
    "tr": "tr-TR",
    "sv": "sv-SE",
    "uk": "uk-UA",
    "id": "id-ID",
    "vi": "vi-VN",
    "th": "th-TH",
}

# Visual theme
BG = "#F3F6FB"
PANEL = "#FFFFFF"
INK = "#17243A"
MUTED = "#758198"
LINE = "#E2E8F1"
ACCENT = "#365CF5"
ACCENT_DARK = "#2948CE"
GREEN = "#14866D"
FONT = "Segoe UI"
