# Phase 6 · AIMark detection accuracy

**AC-04 passed on the paired dataset.** On December 5, 2026, Version 0.4 classified all 100 cases correctly both in process and through the local HTTP API. Only 10 of 50 previously marked files retained detectable marks after separate transformations.

## Requirement and scope

REQ-04 requires detection of the standardized marking in WAV, MP3, PNG, JPEG and MP4. AC-04 requires at least 90% correct classifications across a labeled dataset covering those formats. The primary test uses the original and the direct embedding output. The two runs repeat the same experiment through different interfaces and are reported independently.

[system_service/media.py](../../Version_0.4/system_service/media.py) stores a versioned record in PNG tEXt, JPEG APP15, WAV/MP3 ID3 TXXX or an MP4 freeform tag. [The API](../../Version_0.4/system_service/api.py) uses that implementation. The legacy browser path in watermark.py and detection.py looks for a pixel pattern or audio tones and is outside this evaluation.

## Measured results

The [local JSON](detection-results.json) and [HTTP JSON](detection-http-results.json) record individual decisions, source recipes, hashes, versions and timings. Both ran from commit `5723ecaa623541fb26ab6d9fe3b0538deb7a5f6f`, based on restructure `1c9f42c5f86b43cbfd334d6055cd200b1bd3994b`. The server was a temporary Uvicorn instance of the same checkout mounted at /system on loopback. The HTTP client leaves the remote implementation SHA null because the contract does not expose it.

| Format | Cases per run | TP | TN | FP | FN | Errors | Accuracy | Local seconds | HTTP seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PNG | 20 | 10 | 10 | 0 | 0 | 0 | 100% | 0.103 | 2.388 |
| JPEG | 20 | 10 | 10 | 0 | 0 | 0 | 100% | 0.092 | 2.242 |
| WAV | 20 | 10 | 10 | 0 | 0 | 0 | 100% | 0.125 | 2.144 |
| MP3 | 20 | 10 | 10 | 0 | 0 | 0 | 100% | 0.193 | 2.556 |
| MP4 | 20 | 10 | 10 | 0 | 0 | 0 | 100% | 0.379 | 2.496 |
| **Total** | **100** | **50** | **50** | **0** | **0** | **0** | **100%** | **0.892** | **11.826** |

For every format and overall, precision, recall and specificity were 100%. Both error rates were 0%. Case times include preparation, hashing and detection, including job polling over HTTP. Successful detections also have separate detect_seconds values. Elapsed time including temporary file cleanup was 5.555 s locally with robustness and 11.863 s over HTTP without robustness. Timings depend on the host.

## Dataset and labeling

The [fixture credits and download links](../../Version_0.4/testing/fixtures/README.md) document the five public-domain originals. The remaining 45 sources are synthetic. A separate FFmpeg decode check succeeded for all 50 sources and their SHA-256 digests were distinct.

| Format | Sources and generation parameters |
|---|---|
| PNG | 10 RGB/RGBA textures with gradients, checks, seeded noise and rings. Width 97 + 39i, height 211 + 17i, indices 0–9. |
| JPEG | NASA Earthrise and USFWS bald eagle, unchanged bytes with .jpeg names, plus eight RGB textures using indices 0–7 and quality 55 + 6i. |
| WAV and MP3 | Ten sine clips each, indices 0–9. Frequency 180 + 113i Hz, duration 0.25 + 0.25i s, cycling 22050/44100/48000 Hz, alternating mono and stereo. PCM signed 16-bit or libmp3lame. |
| MP4 | NASA Apollo spacecraft and crescent moon, NPS Deer Creek Falls with audio, plus seven H.264 yuv420p clips with test patterns, bars and a fractal. Sizes 160×120 to 352×216, 10–22 fps, 0.5–2 s. |

The [script](../../Version_0.4/testing/detection_benchmark.py) fixes the recipes before testing. Each original is negative by provenance. Each planned embedding with payload AC-04 is positive by construction, even if embedding fails. No detector output selects or relabels a source. Each case uses the same filename for both labels. Payload recovery is logged separately from the Boolean score. Temporary media is removed after the run. Exact encoding and metadata retention may vary with library and FFmpeg builds.

## Accounting

TP and TN count correctly identified positives and negatives. FP counts a clean file classified as marked. FN counts an intended positive classified as clean. A processing error has no Boolean classification. Missing sources cost both planned cases. Failed embedding costs the positive case. Errors remain in the denominator and are listed by stage.

- Attempts = TP + TN + FP + FN + processing errors.
- Accuracy = (TP + TN) / attempts. Compare the unrounded overall fraction with 0.90.
- Precision = TP / (TP + FP). Recall = TP / (TP + FN).
- Specificity = TN / (TN + FP). FPR = FP / (FP + TN). FNR = FN / (FN + TP).
- These conditional rates use classified cases only. Undefined ratios appear as null or a dash. Exit status 0 means AC-04 passed, 1 means it failed.

## Reproduce from the repository root

Use Python 3.12 and the existing requirements. The measured runs used Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, Mutagen 1.48.1, imageio-ffmpeg 0.8.2 and HTTPX 0.28.1. The JSON records the FFmpeg build. Use the bundled binary with lavfi, libmp3lame and libx264 available.

### Windows PowerShell

```powershell
cd Version_0.4
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s testing
.\.venv\Scripts\python.exe -m testing.detection_benchmark --robustness --output local.json
```

### Linux

```bash
cd Version_0.4
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s testing
python -m testing.detection_benchmark --robustness --output local.json
```

### Optional HTTP run

From Version_0.4 use the same virtual environment in two terminals. On Windows substitute the Python executable above. For a running deployment supply its full system base URL including any /system prefix. The benchmark uploads media and creates 50 jobs, so use a target you control.

```bash
python -m uvicorn system_service.api:app --host 127.0.0.1 --port 8000
# Second terminal
python -m testing.detection_benchmark --base-url http://127.0.0.1:8000 --output http.json
```

The [OpenAPI contract](../../Version_0.4/system_service/openapi.yaml) permits standalone calls without a session header. The client posts multipart file and payload to /watermark-jobs, polls by UUID until completion, downloads /result and posts each file to /detect. It uses a 30-second HTTP timeout and a 60-second polling deadline. The existing service may retain job results in its database.

## Separate robustness experiment

Each transformed file starts from a marked counterpart. The positive label measures survival of the original mark. There are no transformed negatives. These results do not change AC-04.

| Transformation | Detected | Missed | Processing errors |
|---|---:|---:|---:|
| PNG half-size Lanczos resize | 0/10 | 10 | 0 |
| JPEG quality 55 re-encode | 0/10 | 10 | 0 |
| WAV mono 16 kHz PCM | 0/10 | 10 | 0 |
| MP3 64 kbps libmp3lame | 10/10 | 0 | 0 |
| MP4 H.264 CRF 30 with audio copied when present | 0/10 | 10 | 0 |
| **Total** | **10/50 (20%)** | **40** | **0** |

A byte-level spot check of the first example per format found the record prefix before all five transformations and only in MP3 afterward. The conversions used default metadata handling. This supports metadata loss as the explanation for the misses. Other conversion tools may preserve or strip different fields.

## Limitations and follow-up

This small, balanced dataset tests intact API round trips. It contains repeated signal families, synthetic audio and only five stock assets. It cannot establish field accuracy, robustness across editors, authenticity, or legal compliance. The local HTTP test does not measure production networking. Extend the evaluation with independently sourced speech, music, camera files, unrelated metadata and more encoders. Compare metadata-preserving and metadata-stripping workflows with transformed clean controls and repeat on the intended deployment.
