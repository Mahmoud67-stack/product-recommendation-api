from __future__ import annotations

import argparse
import io
import json
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .engine import REQUIRED, Recommender

URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
MAX_BYTES = 50 * 1024 * 1024


def safe(path: str) -> Path:
    p = Path(path)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError("path must be repository-relative")
    return p


def download(output: str) -> None:
    destination = safe(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(URL, timeout=60) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("download exceeds 50 MB")
    workbook: bytes | None = None
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            if name.lower().endswith(".xlsx") and "online" in name.lower():
                workbook = archive.read(name)
                break
            if workbook is None and name.lower().endswith(".xlsx"):
                workbook = archive.read(name)
    if workbook is None:
        raise ValueError("archive does not contain an Excel workbook")
    if not destination.suffix.lower() == ".xlsx":
        destination = destination.with_name("Online Retail.xlsx")
    destination.write_bytes(workbook)
    destination.with_suffix(destination.suffix + ".json").write_text(
        json.dumps(
            {
                "source_url": URL,
                "attribution": "UCI Online Retail, CC BY 4.0",
                "acquired_at": datetime.now(timezone.utc).isoformat(),
                "filename": destination.name,
            },
            indent=2,
        )
    )


def rows_from(path: str) -> list[dict[str, object]]:
    p = safe(path)
    if p.suffix.lower() not in {".xlsx", ".xls"}:
        raise ValueError("input must be an Excel workbook")
    size = p.stat().st_size
    if size > MAX_BYTES:
        raise ValueError("input exceeds 50 MB")
    frame = pd.read_excel(p)
    missing = REQUIRED - set(frame.columns)
    if missing:
        raise ValueError("missing columns: " + ", ".join(sorted(missing)))
    return frame.to_dict("records")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    download_parser = sub.add_parser("download")
    download_parser.add_argument("--output", default="data/Online Retail.xlsx")
    for name in ("prepare", "build", "evaluate"):
        command_parser = sub.add_parser(name)
        command_parser.add_argument("input")
        command_parser.add_argument("--output", default="artifact.json")
    serve_parser = sub.add_parser("serve")
    serve_parser.add_argument("input")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.command == "download":
        download(args.output)
        return
    acquired = datetime.now(timezone.utc).isoformat()
    engine = Recommender(rows_from(args.input), input_path=args.input, acquired_at=acquired)
    if args.command == "serve":
        import uvicorn

        from .api import create_app

        uvicorn.run(create_app(engine), host=args.host, port=args.port)
        return
    artifact = engine.artifact()
    if args.command == "evaluate":
        artifact["evaluation"] = engine.evaluate()
    Path(safe(args.output)).write_text(json.dumps(artifact, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
