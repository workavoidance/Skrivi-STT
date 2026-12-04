"""Explicit offline bundle check; never opens the microphone or types text."""

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--portable-check", type=Path, required=True)
    parser.add_argument("--audio", type=Path)
    args = parser.parse_args()
    try:
        import numpy as np
        from faster_whisper import WhisperModel
        from PySide6.QtWidgets import QApplication, QWidget

        from whisper_dictate.models import LocalModelManager
        from whisper_dictate.runtime import model_cache_directory, portable_directory
        from whisper_dictate.settings import SettingsStore
        from whisper_dictate.windows_startup import startup_manager_for_current_app

        root = portable_directory()
        if root is None:
            raise RuntimeError("This check requires a portable bundle")
        app = QApplication([])
        widget = QWidget()
        manager = LocalModelManager(model_cache_directory())
        model_path = manager.verify_installed("small", thorough=True)
        settings = SettingsStore.for_user()
        settings.save(settings.load().settings)
        assert settings.path.is_relative_to(root)
        assert model_path.is_relative_to(root)
        assert not startup_manager_for_current_app().available
        model = WhisperModel(
            str(model_path), device="cpu", compute_type="int8", local_files_only=True
        )
        audio = str(args.audio) if args.audio else np.zeros(16000, dtype=np.float32)
        segments, info = model.transcribe(audio, language="en", beam_size=5)
        text = " ".join(segment.text.strip() for segment in segments).strip()
        result = dict(
            ok=True,
            model=str(model_path),
            settings=str(settings.path),
            transcription=text,
            language=info.language,
            gui=True,
            startup_disabled=True,
        )
        widget.close()
        app.quit()
    except Exception as error:
        result = dict(ok=False, error=str(error))
    args.portable_check.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return 0 if result["ok"] else 1
