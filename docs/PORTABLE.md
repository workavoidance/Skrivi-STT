# Skrivi Snakk: portable local test

Extract the complete folder to a writable Windows 11 x64 disk or USB drive, then double-click **Skrivi.exe**. Keep the EXE, portable.flag and all subfolders together. No installer, separate Python setup or first-run model download is required.

Models and preferences live in **data/** beside the executable. Move the whole folder to keep them. Close the app before moving or unplugging it. Existing installed-app settings and personal word lists are not imported. A slow USB drive may increase startup/model loading time. This test package is unsigned; existing signed engine files retain their signatures.

Includes the verified multilingual Small model. Missing models cause an error on launch, never an automatic download. Explicit downloads remain available in Settings.

Automatic Windows startup is disabled in portable speech-app builds. The apps still use normal Windows audio/input services and temporary operating-system facilities; this is not a claim of leaving no OS traces. Use a supported PC with enough RAM; initial validation targets this Windows 11 x64 machine. A separate clean-PC test is still required.

Updates: preserve your data folder and replace only the application files according to a future portable update procedure. Do not overwrite your data with the empty preferences from another copy. No updater or installer is run automatically.

## Build provenance

Task worktree: portable-snakk-20261204; parent source commit: b5a5564ee3c4a2001cfefdef733c7690da972d7a. This isolated worktree exists to package and validate the portable edition while preserving the integration checkout and its local changes. package.json records the exact source commit and every supplied file hash. Build evidence stays under ignored build/portable-evidence. Existing cached model/runtime inputs are copied and hash-checked, never modified or downloaded by the builder.

Snakk keeps CTranslate2 4.8.2, tokenizers 0.23.2 and ONNX Runtime 1.30.0 from the working environment. PyAV uses 18.1.1 because the package index withdrew 18.1.0 for an audio-decoding memory-corruption bug. No model weights or inference settings are changed.

## Build

Use a dedicated Python 3.14 build environment with PySide6 Essentials 6.11.2 and PyInstaller 6.22.2. Snakk uses requirements-portable.txt; Lytt additionally requires langdetect 1.0.9. Commit all source changes first. The destination must not exist.

```powershell
python tools/build_portable_folder.py --model-cache C:/path/to/Skrivi/models --output dist/Skrivi-Snakk-Portable
```

Keep generated bundles, evidence and archives out of Git. Validate the executable after moving the complete folder, with host cache paths redirected to empty directories.
