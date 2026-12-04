"""Public FH-v1 symbols, duration rules and supported lossless input profiles."""

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import struct
import subprocess

import soundfile as sf


PROFILE = "fh-v1"
SUPPORTED_RATES = (44_100, 48_000)
FREQUENCIES = (3000, 3600, 4200, 4800, 5400, 6000, 6600, 7200)
MIN_SECONDS = 30
DESIGN_LIMIT_SECONDS = 600
HOPS_PER_SECOND = 10
BLOCK_SYMBOLS = 64
EXTENSION_LENGTHS = (64, 128, 256, 512, 1024)
SEED = b"ECE30861-AUDIO-FH-V1"


class AudioError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def require_profile(profile):
    if profile != PROFILE:
        raise AudioError("UNSUPPORTED_AUDIO", f"Unsupported watermark profile {profile!r}.")


def _symbols(domain, count):
    prefix = SEED + b"\0" + domain + b"\0"
    stream = bytearray()
    for counter in range((count + 31) // 32):
        stream.extend(sha256(prefix + counter.to_bytes(8, "big")).digest())
    return tuple(byte & 7 for byte in stream[:count])


SYNC = _symbols(b"SYNC", 16)
MARKER = _symbols(b"MARKER", 48)
CORE = SYNC + MARKER
EXTENSION = _symbols(b"EXTENSION", max(EXTENSION_LENGTHS))


def extension_length(source_frames, sample_rate):
    """Size one cycle from decoded sample frames per channel."""
    if sample_rate not in SUPPORTED_RATES:
        raise AudioError("UNSUPPORTED_AUDIO", "FH-v1 requires a 44100 or 48000 Hz sample rate.")
    if source_frames < MIN_SECONDS * sample_rate:
        raise AudioError(
            "SOURCE_TOO_SHORT",
            f"Source must contain at least {MIN_SECONDS} seconds of audio "
            f"(measured {source_frames / sample_rate:.9f} seconds, {source_frames} frames at {sample_rate} Hz).",
        )
    design_frames = min(source_frames, DESIGN_LIMIT_SECONDS * sample_rate)
    complete_hops = design_frames // (sample_rate // HOPS_PER_SECOND)
    return min(max(EXTENSION_LENGTHS), 1 << ((complete_hops // 4).bit_length() - 1))


def build_cycle(extension_symbol_count):
    if extension_symbol_count not in EXTENSION_LENGTHS:
        raise ValueError(f"Unsupported FH-v1 extension length {extension_symbol_count}.")
    cycle = []
    for start in range(0, extension_symbol_count, BLOCK_SYMBOLS):
        cycle.extend(CORE)
        cycle.extend(EXTENSION[start : start + BLOCK_SYMBOLS])
    return tuple(cycle)


def _wav_data_bytes(raw):
    """Check the RIFF bounds independently. Some readers silently shorten truncated WAV."""
    raw.seek(0, 2)
    file_end = raw.tell()
    raw.seek(0)
    header = raw.read(12)
    if len(header) != 12 or header[:4] != b"RIFF" or header[8:] != b"WAVE":
        raise AudioError("INVALID_AUDIO", "Invalid RIFF/WAVE header.")
    riff_end = 8 + struct.unpack_from("<I", header, 4)[0]
    if not 12 <= riff_end <= file_end:
        raise AudioError("INVALID_AUDIO", "The WAV file does not contain its declared RIFF data.")
    if file_end != riff_end + (riff_end & 1) and file_end != riff_end:
        raise AudioError("INVALID_AUDIO", "Unexpected data after the declared WAV timeline.")
    data_bytes = None
    while raw.tell() < riff_end:
        if riff_end - raw.tell() < 8:
            raise AudioError("INVALID_AUDIO", "Incomplete WAV chunk header.")
        chunk_header = raw.read(8)
        if len(chunk_header) != 8:
            raise AudioError("INVALID_AUDIO", "Incomplete WAV chunk header.")
        tag, size = struct.unpack("<4sI", chunk_header)
        end = raw.tell() + size
        if end > riff_end:
            raise AudioError("INVALID_AUDIO", "Truncated WAV chunk.")
        if tag == b"data":
            if data_bytes is not None:
                raise AudioError("UNSUPPORTED_AUDIO", "Multiple WAV data chunks are unsupported.")
            data_bytes = size
        # Some writers omit the alignment byte on a final odd-sized chunk.
        raw.seek(min(riff_end, end + (size & 1)))
    if data_bytes is None:
        raise AudioError("INVALID_AUDIO", "The WAV file has no data chunk.")
    return data_bytes


def _flac_declared_frames(raw):
    header = raw.read(42)
    if len(header) != 42 or header[4] & 0x7f or header[5:8] != b"\x00\x00\x22":
        raise AudioError("INVALID_AUDIO", "FLAC is missing its initial 34-byte STREAMINFO block.")
    total = int.from_bytes(header[18:26], "big") & ((1 << 36) - 1)
    if not total:
        raise AudioError("UNSUPPORTED_AUDIO", "FH-v1 requires a FLAC stream with a declared sample count.")
    return total


def _check_flac_frames(path, channels, declared):
    # libsndfile stops at STREAMINFO's sample count even when more frames follow.
    # FFmpeg decodes through the physical end. Count PCM bytes in bounded blocks.
    try:
        import imageio_ffmpeg

        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError, OSError) as exc:
        raise AudioError("UNSUPPORTED_AUDIO", "Checking FLAC timelines requires the project's FFmpeg dependency.") from exc
    command = [ffmpeg, "-nostdin", "-v", "error", "-xerror", "-f", "flac", "-i", str(Path(path).resolve()),
               "-map", "0:a:0", "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"]
    try:
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as decoder:
            count = sum(len(chunk) for chunk in iter(lambda: decoder.stdout.read(262_144), b""))
            exit_code = decoder.wait()
    except OSError as exc:
        raise AudioError("UNSUPPORTED_AUDIO", f"Could not start the FLAC timeline check: {exc}") from exc
    if exit_code or count != declared * channels * 2:
        raise AudioError("INVALID_AUDIO", "FLAC data could not be decoded to its declared sample count.")


@contextmanager
def open_audio(path):
    """Yield a seekable decoded stream and classify malformed or unsupported inputs."""
    try:
        raw = Path(path).open("rb")
    except OSError as exc:
        raise AudioError("INVALID_AUDIO", f"Cannot open input audio: {exc}") from exc
    with raw:
        magic = raw.read(12)
        raw.seek(0)
        data_bytes = None
        flac_frames = None
        if magic[:4] == b"RIFF" and magic[8:] == b"WAVE":
            data_bytes = _wav_data_bytes(raw)
            raw.seek(0)
        elif magic[:4] == b"fLaC":
            flac_frames = _flac_declared_frames(raw)
            raw.seek(0)
        elif (magic[4:8] == b"ftyp" or magic.startswith((b"ID3", b"OggS", b"FORM", b"RIFX", b"RF64"))
              or len(magic) >= 2 and magic[0] == 0xff and magic[1] & 0xe0 == 0xe0):
            raise AudioError("UNSUPPORTED_AUDIO", "FH-v1 supports PCM WAV and native FLAC containers.")
        try:
            audio = sf.SoundFile(raw)
        except (sf.SoundFileError, OSError) as exc:
            raise AudioError("INVALID_AUDIO", f"Audio could not be decoded: {exc}") from exc
        with audio:
            if audio.format not in ("WAV", "WAVEX", "FLAC") or audio.subtype not in ("PCM_16", "PCM_24"):
                raise AudioError("UNSUPPORTED_AUDIO", "FH-v1 supports 16- or 24-bit PCM WAV and FLAC.")
            if audio.channels not in (1, 2) or audio.samplerate not in SUPPORTED_RATES:
                raise AudioError("UNSUPPORTED_AUDIO", "FH-v1 supports mono or stereo at 44100 or 48000 Hz.")
            if audio.sections != 1 or (audio.format != "FLAC" and data_bytes is None):
                raise AudioError("UNSUPPORTED_AUDIO", "Expected a single FLAC stream or little-endian RIFF/WAVE.")
            sample_bytes = 2 if audio.subtype == "PCM_16" else 3
            if data_bytes is not None and data_bytes != audio.frames * audio.channels * sample_bytes:
                raise AudioError("INVALID_AUDIO", "WAV data size does not match complete decoded sample frames.")
            if audio.format == "FLAC":
                if flac_frames != audio.frames:
                    raise AudioError("INVALID_AUDIO", "Invalid FLAC sample count.")
                _check_flac_frames(path, audio.channels, flac_frames)
            yield audio
