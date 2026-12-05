"""AC-04 paired detection benchmark. Run from Version_0.4 with python -m testing.detection_benchmark."""

import argparse
from contextlib import nullcontext
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from uuid import UUID

import httpx
import imageio_ffmpeg
import numpy as np
from PIL import Image

if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from system_service import media

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "testing" / "fixtures"
MIME = {"png": "image/png", "jpeg": "image/jpeg", "wav": "audio/wav",
        "mp3": "audio/mpeg", "mp4": "video/mp4"}
THRESHOLD = 0.90
PAYLOAD = "AC-04"
TRANSFORMS = {"png": "half-size PNG", "jpeg": "JPEG quality 55",
              "wav": "mono 16 kHz PCM", "mp3": "64 kbps MP3",
              "mp4": "H.264 CRF 30"}


def recipes():
    """Each recipe names a source before any detector or encoder is invoked."""
    for name in ("earthrise.jpg", "bald-eagle.jpg", "apollo-spacecraft.mp4",
                 "crescent-moon.mp4", "deer-creek-falls.mp4"):
        yield {"name": name.replace(".jpg", ".jpeg"), "fixture": name}
    for ext, count in (("png", 10), ("jpeg", 8)):
        for i in range(count):
            yield {"name": f"texture-{i}.{ext}", "width": 97 + 39*i, "height": 211 + 17*i,
                   "pattern": ("gradient", "checks", "noise", "rings")[i % 4],
                   "seed": i, "mode": "RGBA" if ext == "png" and i % 2 else "RGB",
                   **({"quality": 55 + 6*i} if ext == "jpeg" else {})}
    for ext, codec in (("wav", "pcm_s16le"), ("mp3", "libmp3lame")):
        for i in range(10):
            rate = (22050, 44100, 48000)[i % 3]
            signal = f"sine=frequency={180+113*i}:duration={0.25+0.25*i}:sample_rate={rate}"
            yield {"name": f"tone-{i}.{ext}", "lavfi": signal,
                   "options": ["-ac", str(1+i % 2), "-c:a", codec]}
    for i, pattern in enumerate(("testsrc", "testsrc2", "smptebars", "rgbtestsrc",
                                 "mandelbrot", "smptehdbars", "testsrc2")):
        yield {"name": f"clip-{i}.mp4",
               "lavfi": f"{pattern}=size={160+32*i}x{120+16*i}:rate={10+2*i}",
               "options": ["-t", str(0.5 + i/4), "-c:v", "libx264", "-pix_fmt", "yuv420p"]}


def ffmpeg(path, *args):
    result = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-loglevel",
                             "error", "-y", *args, "-threads", "1", str(path)],
                            capture_output=True, timeout=60)
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors="replace")[-500:])
    return path.read_bytes()


def source(recipe, root):
    if "fixture" in recipe:
        return (FIXTURES / recipe["fixture"]).read_bytes()
    path = root / recipe["name"]
    if "lavfi" in recipe:
        return ffmpeg(path, "-f", "lavfi", "-i", recipe["lavfi"], *recipe["options"])
    i = recipe["seed"]
    y, x = np.indices((recipe["height"], recipe["width"]))
    pattern = recipe["pattern"]
    if pattern == "gradient":
        v = x + 2*y
    elif pattern == "checks":
        v = ((x // (5+i) + y // (5+i)) % 2) * 255
    elif pattern == "rings":
        v = np.hypot(x - x.mean(), y - y.mean()).astype(int) * (i+1)
    else:
        v = np.random.default_rng(i).integers(0, 256, x.shape)
    channels = [v, 3*v + 17*i, 255-v + 23*i]
    if recipe["mode"] == "RGBA":
        channels.append(x + y)
    Image.fromarray(np.stack(channels, axis=-1).astype("uint8")).save(
        path, quality=recipe.get("quality", 90))
    return path.read_bytes()


def transform(data, ext, root):
    if ext in ("png", "jpeg"):
        out = BytesIO()
        with Image.open(BytesIO(data)) as image:
            if ext == "png":
                image.resize((image.width//2, image.height//2), Image.Resampling.LANCZOS).save(out, "PNG")
            else:
                image.save(out, "JPEG", quality=55)
        return out.getvalue()
    path = root / ("input." + ext)
    path.write_bytes(data)
    options = {"wav": ["-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le"],
               "mp3": ["-c:a", "libmp3lame", "-b:a", "64k"],
               "mp4": ["-c:v", "libx264", "-crf", "30", "-c:a", "copy"]}
    return ffmpeg(root / ("output." + ext), "-i", str(path), *options[ext])


class HttpSystem:
    """Standalone OpenAPI client. All paths stay under the configured system URL."""

    def __init__(self, client):
        self.client = client

    def request(self, method, path, status=200, **kwargs):
        response = self.client.request(method, path, **kwargs)
        response.raise_for_status()
        if response.status_code != status:
            raise ValueError(f"Unexpected HTTP status {response.status_code} for {path}")
        return response

    def embed(self, data, name, payload):
        files = {"file": (name, data, MIME[name.split(".")[-1]])}
        job = self.request("POST", "watermark-jobs", 202, files=files, data={"payload": payload}).json()
        path = f"watermark-jobs/{UUID(job['id'])}"
        deadline = perf_counter() + 60
        while job["status"] in ("queued", "processing"):
            if perf_counter() >= deadline:
                raise TimeoutError("Job polling exceeded 60 seconds")
            sleep(0.05)
            job = self.request("GET", path).json()
        if job["status"] != "completed":
            raise RuntimeError(job.get("error") or job["status"])
        return self.request("GET", path + "/result").content

    def detect(self, data, name):
        files = {"file": (name, data, MIME[name.split(".")[-1]])}
        result = self.request("POST", "detect", files=files).json()
        confidence = result["confidence"]
        if (type(confidence) not in (int, float) or not 0 <= confidence <= 1
                or result["mediaKind"] != files["file"][2].split("/")[0]):
            raise ValueError("Invalid detection confidence or mediaKind")
        return result


def metrics(rows):
    counts = {"tp": 0, "tn": 0, "fp": 0, "fn": 0, "processing_errors": 0}
    for row in rows:
        if row["error"] is not None:
            counts["processing_errors"] += 1
        else:
            correct = row["expected"] == row["detected"]
            counts[("t" if correct else "f") + ("p" if row["detected"] else "n")] += 1
    tp, tn, fp, fn = (counts[k] for k in ("tp", "tn", "fp", "fn"))

    def ratio(n, d):
        return n / d if d else None

    return {**counts, "attempted": len(rows), "accuracy": ratio(tp+tn, len(rows)),
            "precision": ratio(tp, tp+fp), "recall": ratio(tp, tp+fn),
            "specificity": ratio(tn, tn+fp), "false_positive_rate": ratio(fp, fp+tn),
            "false_negative_rate": ratio(fn, fn+tp),
            "seconds": sum(r["seconds"] for r in rows)}


def passes(stats):
    return stats["accuracy"] is not None and stats["accuracy"] >= THRESHOLD


def summarize(rows):
    return {"overall": metrics(rows),
            "per_format": {ext: metrics([r for r in rows if r["format"] == ext]) for ext in MIME},
            "results": rows}


def attempt(system, name, expected, prepare, stage):
    start = perf_counter()
    ext = name.split(".")[-1]
    row = {"name": name, "format": ext, "expected": expected, "detected": None, "error": None}
    data = None
    try:
        data = prepare()
        if not data:
            data = None
            raise ValueError("Empty media")
        row["sha256"] = hashlib.sha256(data).hexdigest()
        stage = "detect"
        detect_start = perf_counter()
        result = system.detect(data, name)
        row["detect_seconds"] = perf_counter() - detect_start
        if type(result["detected"]) is not bool:
            raise ValueError("Expected a Boolean detection")
        row["detected"] = result["detected"]
        row["payload"] = result.get("payload")
    except Exception as exc:  # Keep every planned case, even when preparation fails.
        row["error"] = f"{stage}: {type(exc).__name__}: {exc}"
    row["seconds"] = perf_counter() - start
    return row, data


def run(system, root, robust):
    primary, transformed = [], []
    manifest = list(recipes())
    for recipe in manifest:
        name = recipe["name"]
        original, raw = attempt(system, name, False, lambda: source(recipe, root), "source")
        primary.append(original)

        def mark():
            if raw is None:
                raise ValueError("Source unavailable: " + original["error"])
            return system.embed(raw, name, PAYLOAD)

        positive, marked = attempt(system, name, True, mark, "embed")
        primary.append(positive)
        if robust:
            ext = positive["format"]

            def convert():
                if marked is None:
                    raise ValueError("Marked file unavailable: " + positive["error"])
                return transform(marked, ext, root)

            row, _ = attempt(system, name, True, convert, "transform")
            row["transformation"] = TRANSFORMS[ext]
            transformed.append(row)
    summary = summarize(primary)
    report = {"dataset": {"sources": manifest, "payload": PAYLOAD,
                          "provenance": "Public-domain testing/fixtures (see README.md there) "
                                        "plus deterministic NumPy/Pillow textures and FFmpeg lavfi.",
                          "labels": "Original negative; intended marked counterpart positive."},
              "primary": summary, "threshold": THRESHOLD, "ac04_pass": passes(summary["overall"])}
    if robust:
        report["robustness"] = summarize(transformed)
    return report


def git_sha():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def display(title, summary):
    print(title)
    print("Format    N  TP  TN  FP  FN Err    Acc   Prec Recall   Spec    FPR    FNR   Seconds")
    for label, m in [*summary["per_format"].items(), ("All", summary["overall"])]:
        counts = ("attempted", "tp", "tn", "fp", "fn", "processing_errors")
        rates = ("accuracy", "precision", "recall", "specificity", "false_positive_rate",
                 "false_negative_rate")
        print(f"{label:6}" + "".join(f"{m[k]:4}" for k in counts)
              + "".join(f"{m[k]:7.1%}" if m[k] is not None else "      -" for k in rates)
              + f"{m['seconds']:10.3f}")
    for row in summary["results"]:
        if row["error"]:
            print(row["name"], "positive" if row["expected"] else "negative", row["error"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", help="System API base including any /system prefix")
    parser.add_argument("--robustness", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("detection-report.json"))
    args = parser.parse_args()
    start = perf_counter()
    date = datetime.now(timezone.utc).isoformat()
    client = nullcontext()
    if args.base_url:
        url = httpx.URL(args.base_url)
        if url.scheme not in ("https", "http") or not url.host or url.userinfo or url.query or url.fragment:
            parser.error("Use an HTTP(S) system URL without credentials, query or fragment")
        loopback = url.host in ("127.0.0.1", "localhost", "::1")
        client = httpx.Client(base_url=url, timeout=30, trust_env=not loopback)
    with TemporaryDirectory() as directory, client as connection:
        report = run(HttpSystem(connection) if connection else media, Path(directory), args.robustness)
    report.update(started_utc=date, elapsed_seconds=perf_counter()-start, benchmark_git_sha=git_sha(),
                  implementation=args.base_url or "Version_0.4/system_service/media.py",
                  implementation_git_sha=None if args.base_url else git_sha(),
                  python=platform.python_version(),
                  packages={k: version(k) for k in ("numpy", "Pillow", "mutagen", "imageio-ffmpeg", "httpx")})
    try:
        report["ffmpeg"] = imageio_ffmpeg.get_ffmpeg_version()
    except Exception as exc:
        report["ffmpeg"] = f"Unavailable: {exc}"
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    display("AC-04 primary", report["primary"])
    if args.robustness:
        display("Robustness (marked only, excluded from AC-04)", report["robustness"])
    print(f"AC-04 (>= {THRESHOLD:.0%}): {'PASS' if report['ac04_pass'] else 'FAIL'}"
          f" | {report['elapsed_seconds']:.3f}s | {args.output}")
    return 0 if report["ac04_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
