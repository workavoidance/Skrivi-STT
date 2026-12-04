"""Archive only manifest-listed files; exclude test caches, settings and user data."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    bundle = args.bundle.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(output)
    manifest = json.loads((bundle / "package.json").read_text(encoding="utf-8"))
    files = dict(manifest["files"])
    files["package.json"] = hashlib.sha256(
        (bundle / "package.json").read_bytes()
    ).hexdigest()
    partial = output.with_suffix(".partial.zip")
    total = 0
    with zipfile.ZipFile(
        partial, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=3, allowZip64=True
    ) as archive:
        for index, (relative, expected) in enumerate(files.items(), 1):
            source = (bundle / relative).resolve()
            if not source.is_relative_to(bundle):
                raise ValueError("Unsafe manifest path")
            digest = hashlib.sha256()
            with (
                source.open("rb") as reader,
                archive.open(
                    bundle.name + "/" + relative, "w", force_zip64=True
                ) as writer,
            ):
                while chunk := reader.read(1024 * 1024):
                    digest.update(chunk)
                    writer.write(chunk)
                    total += len(chunk)
            if digest.hexdigest() != expected:
                raise ValueError("Changed payload file: " + relative)
            if index % 3000 == 0:
                print(f"{bundle.name}: {index}/{len(files)} files", flush=True)
    with zipfile.ZipFile(partial) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError("Archive CRC failure: " + bad)
    partial.rename(output)
    with output.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    report = {
        "archive": output.name,
        "zip_bytes": output.stat().st_size,
        "uncompressed_bytes": total,
        "sha256": checksum,
        "files": len(files),
        "crc_verified": True,
    }
    output.with_suffix(".json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
