"""Encode or detect the FH-v1 audio watermark and print a JSON report."""

import argparse
import json
from pathlib import Path

from . import detect_audio_watermark, watermark_audio


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    encode = commands.add_parser("encode", help="Embed FH-v1 in a new WAV or FLAC file")
    encode.add_argument("input", type=Path, help="Source WAV or FLAC, at least 30 seconds long")
    encode.add_argument("output", type=Path, help="New output path")
    encode.add_argument("--verify", action="store_true", help="Require blind detection before publishing")
    detect = commands.add_parser("detect", help="Search a WAV or FLAC file for FH-v1")
    detect.add_argument("input", type=Path, help="Recording or excerpt to analyze")
    args = parser.parse_args()

    if args.command == "encode":
        report = watermark_audio(args.input, args.output, verify=args.verify)
    else:
        report = detect_audio_watermark(args.input)
    print(json.dumps(report, indent=2, allow_nan=False))
    if report["status"] in {"success", "MARKER_DETECTED"}:
        return 0
    if report["status"] in {"degraded", "MARKER_NOT_FOUND", "INCONCLUSIVE", "INSUFFICIENT_AUDIO"}:
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
