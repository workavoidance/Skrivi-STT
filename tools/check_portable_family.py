"""Validate relocated portable apps using authored inputs and empty host data paths."""

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path


def run(command, env, evidence, label, input=None, timeout=240):
    process = subprocess.Popen(
        [str(x) for x in command],
        cwd=evidence,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        stdout, stderr = process.communicate(input, timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True
        )
        raise RuntimeError(label + " timed out") from None
    (evidence / (label + "-process.json")).write_text(
        json.dumps(
            {"exit_code": process.returncode, "stdout": stdout, "stderr": stderr},
            indent=2,
        ),
        encoding="utf-8",
    )
    if process.returncode:
        raise RuntimeError(
            label + " failed; see " + str(evidence / (label + "-process.json"))
        )
    return stdout


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--snakk", type=Path, required=True)
    parser.add_argument("--lytt", type=Path, required=True)
    parser.add_argument("--rett", type=Path)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument(
        "--skip-integrity",
        action="store_true",
        help="Repeat only functional checks after prior file verification",
    )
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    for key in ("PYTHONPATH", "PYTHONHOME", "PYTHONUSERBASE"):
        env.pop(key, None)
    for key in (
        "LOCALAPPDATA",
        "APPDATA",
        "USERPROFILE",
        "HOME",
        "TEMP",
        "TMP",
        "SKRIVI_TTS_DATA",
        "SKRIVI_CACHE_DIR",
        "HF_HOME",
        "HF_MODULES_CACHE",
    ):
        path = evidence / "empty-host" / key
        path.mkdir(parents=True, exist_ok=True)
        env[key] = str(path)
    env.update(
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        HF_HUB_DISABLE_TELEMETRY="1",
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONNOUSERSITE="1",
        HTTP_PROXY="http://127.0.0.1:9",
        HTTPS_PROXY="http://127.0.0.1:9",
        ALL_PROXY="http://127.0.0.1:9",
        NO_PROXY="",
        QT_QPA_PLATFORM="offscreen",
    )
    env["PATH"] = os.environ["WINDIR"] + "/System32;" + os.environ["WINDIR"]
    for name in ("snakk", "lytt", "rett"):
        folder = getattr(args, name)
        if folder is None:
            continue
        folder = folder.resolve()
        setattr(args, name, folder)
        if args.skip_integrity:
            continue
        manifest = json.loads((folder / "package.json").read_text(encoding="utf-8"))
        for relative, expected in manifest["files"].items():
            target = (folder / relative).resolve()
            assert target.is_relative_to(folder)
            with target.open("rb") as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
            if actual != expected:
                raise RuntimeError("Package hash mismatch: " + str(target))
        print(name + ": package hashes verified", flush=True)
    # Qt offscreen on Windows has no system fonts.
    # Use Windows font rendering for the synthetic OCR image.
    lytt_env = dict(env, QT_QPA_PLATFORM="windows")
    run(
        [args.lytt / "SkriviTTS.exe", "--check-startup"],
        lytt_env,
        evidence,
        "lytt-startup",
    )
    run(
        [args.lytt / "SkriviTTS.exe", "--portable-check", evidence / "lytt.json"],
        lytt_env,
        evidence,
        "lytt",
    )
    lytt = json.loads((evidence / "lytt.json").read_text())
    assert lytt["ok"], lytt
    print("Lytt: both voices cold/warm and OCR passed", flush=True)
    run(
        [
            args.snakk / "Skrivi.exe",
            "--portable-check",
            evidence / "snakk.json",
            "--audio",
            evidence / "kokoro-v1.0-onnx0.wav",
        ],
        env,
        evidence,
        "snakk",
    )
    snakk = json.loads((evidence / "snakk.json").read_text())
    assert snakk["ok"], snakk
    assert "short reading test" in snakk["transcription"].lower(), snakk
    print("Snakk: offline speech transcription passed", flush=True)
    rett = None
    if args.rett:
        run(
            [args.rett / "SkriviRett.exe", "--self-test", evidence / "rett.json"],
            env,
            evidence,
            "rett",
        )
        rett = json.loads((evidence / "rett.json").read_text())
        assert rett["ok"] and rett["portable"], rett
        print("Rett: spelling, dictionary and undo passed", flush=True)
        speech_env = dict(env, SKRIVI_CACHE_DIR=str(args.rett / "data"))
        speech = run(
            [
                args.rett / "data/runtime/python/python.exe",
                args.rett / "_internal/desktop/worker.py",
                "--speech-check",
            ],
            speech_env,
            evidence,
            "rett-speech",
            input=json.dumps({"text": "Dette er en kort norsk tekst."}) + "\n",
        )
        assert json.loads(speech)["ok"], speech
        runtime = run(
            [
                args.rett / "data/runtime/python/python.exe",
                "-c",
                (
                    "import json,sys,torch; print(json.dumps({"
                    "'prefix':sys.prefix,'base_prefix':sys.base_prefix,"
                    "'torch':torch.__file__,'path':sys.path}))"
                ),
            ],
            speech_env,
            evidence,
            "rett-runtime",
        )
        runtime = json.loads(runtime)
        assert Path(runtime["base_prefix"]).is_relative_to(args.rett)
        assert Path(runtime["torch"]).is_relative_to(args.rett)
        print("Rett: bundled Norwegian speech and isolated Python passed", flush=True)
    assert not any((evidence / "empty-host/LOCALAPPDATA").rglob("*"))
    assert not any((evidence / "empty-host/APPDATA").rglob("*"))
    report = {
        "ok": True,
        "snakk": snakk,
        "lytt": lytt,
        "rett": rett,
        "host_appdata_empty": True,
        "network": "offline flags and blocked proxy; no system firewall change",
        "clean_pc_tested": False,
    }
    (evidence / "report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print("Portable family checks passed", flush=True)


if __name__ == "__main__":
    main()
