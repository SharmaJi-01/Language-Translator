# Sharmaji Language Translator

A small Python desktop translator built with Tkinter. It uses MyMemory for text translation, Windows Voice Typing for microphone input, and online female neural voices for translated speech.

## Run

```powershell
python -m pip install -r requirements.txt
python main.py
```

Voice input requires Windows Voice Typing, microphone access, an internet connection, and a supported active Windows input language. Spoken playback needs an internet connection and sends translated text to Microsoft's online speech service.

## Project layout

```text
main.py
requirements.txt
translation_app/
├── __init__.py
├── assets/
│   └── sharmaji-mark.png
├── config.py
├── ui.py
└── services/
    ├── __init__.py
    ├── speech.py
    ├── translation.py
    └── voice_input.py
```

- `main.py` starts the desktop app.
- `translation_app/config.py` holds language options, UI settings, and theme tokens.
- `translation_app/ui.py` builds the Tkinter interface and coordinates user actions.
- `translation_app/services/translation.py` contains the translation provider contract and MyMemory implementation.
- `translation_app/services/speech.py` streams female neural speech and word timings for synchronized highlighting.
- `translation_app/services/voice_input.py` opens Windows Voice Typing for the focused text box.

## Extension points

To use a different translation provider, implement `TranslationProvider` in `services/translation.py` and pass an instance to `LanguageTranslator` in `ui.py`. Add or adjust language options in `config.py`. Operating-system voice input stays isolated in `services/voice_input.py`.
