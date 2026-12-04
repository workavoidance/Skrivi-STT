"""Build Snakk with its verified Small model and fresh folder-local settings."""

import argparse
import json
import shutil
import sys
from pathlib import Path

from portable_support import build_gui, copy_file, copy_tree, revision, seal

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(output)
    commit = revision(ROOT)
    sys.path.insert(0, str(ROOT / "src"))
    from whisper_dictate.models import MODEL_MANIFEST, LocalModelManager

    manager = LocalModelManager(ROOT / "build/model-validation")
    spec = manager.spec("small")
    source = args.model_cache / "installed/small"
    manager.verify_directory(source, spec, thorough=True)
    gui = build_gui(
        ROOT,
        "Skrivi",
        ROOT / "src/whisper_dictate/__main__.py",
        [
            "--paths",
            str(ROOT / "src"),
            "--collect-all",
            "faster_whisper",
            "--collect-all",
            "ctranslate2",
            "--collect-all",
            "tokenizers",
            "--collect-all",
            "sounddevice",
            "--collect-all",
            "winrt.windows.applicationmodel",
            "--hidden-import",
            "pynput.keyboard._win32",
            "--hidden-import",
            "pynput.mouse._win32",
        ],
        ROOT / "assets/skrivi.ico",
    )
    shutil.copytree(gui, output)
    receipts = {}
    target = output / "data/models/installed/small"
    for item in spec.files:
        copy_file(source / item.path, target / item.path, receipts)
    (target / MODEL_MANIFEST).write_text(
        json.dumps(manager._manifest_document(spec), indent=2), encoding="utf-8"
    )
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        shutil.copy2(ROOT / name, output / name)
    copy_tree(
        ROOT / "src/whisper_dictate",
        output / "source/whisper_dictate",
        receipts,
        ignore=("__pycache__",),
    )
    shutil.copy2(ROOT / "docs/PORTABLE.md", output / "READ-ME.md")
    (output / "BUILD_INFO.json").write_text(
        json.dumps({"build_id": "portable-test-" + commit[:8], "development": False}),
        encoding="utf-8",
    )
    seal(ROOT, output, commit, receipts, "Skrivi Snakk")


if __name__ == "__main__":
    main()
