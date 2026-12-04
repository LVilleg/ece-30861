"""Bounded-memory FH-v1 encoding for seekable PCM WAV and FLAC."""

import os
from pathlib import Path
import tempfile

import numpy as np
import soundfile as sf

from .protocol import (
    AudioError, DESIGN_LIMIT_SECONDS, FREQUENCIES, HOPS_PER_SECOND,
    MIN_SECONDS, PROFILE, build_cycle, extension_length, open_audio, require_profile,
)


MAX_PEAK = 10 ** (-45 / 20)
RMS_FRACTION = 0.04
QUIET_RMS = 1e-4
RAMP_SECONDS = 0.005
OUTPUT_FORMATS = {".wav": "WAV", ".flac": "FLAC"}


def _decoded_count(audio):
    # Count samples from the decoder before creating output or sizing the cycle.
    buffer = np.empty((65_536, audio.channels), dtype=np.int32)
    frames = 0
    try:
        while True:
            block = audio.read(out=buffer)
            if not len(block):
                break
            frames += len(block)
        if frames != audio.frames:
            raise AudioError("INVALID_AUDIO", "Decoded frame count differs from the audio header.")
        audio.seek(0)
    except sf.SoundFileError as exc:
        raise AudioError("INVALID_AUDIO", f"Could not decode the complete audio: {exc}") from exc
    return frames


def _tone_bank(rate, length):
    # Each full hop contains an integer number of periods at every bank frequency.
    # Starting at zero thus continues the oscillator phase across all full hops.
    times = np.arange(length) / rate
    tones = np.sin(2 * np.pi * np.asarray(FREQUENCIES)[:, None] * times)
    if length == 1:
        return tones
    ramp = min(round(rate * RAMP_SECONDS), length // 2)
    fade = 0.5 - 0.5 * np.cos(np.pi * np.arange(ramp) / ramp)
    tones[:, :ramp] *= fade
    tones[:, -ramp:] *= fade[::-1]
    return tones


def _mix_hop(samples, tone, scale):
    """Return whether any PCM changed, whether headroom limited it, and whether it was quiet."""
    # DC offsets do not mask an audible tone. Remove each channel's mean only
    # in the energy measurement, leaving the original samples intact.
    dc = samples.mean(axis=0)
    rms = np.sqrt(max(0.0, np.mean(np.square(samples)) - np.mean(dc * dc)))
    if rms < QUIET_RMS:
        return False, False, True
    amplitude = min(MAX_PEAK, rms * RMS_FRACTION)
    # Round the addition to the original sample lattice, preserving untouched samples.
    delta = np.rint(amplitude * scale * tone) / scale
    highest_sample = 1 - 1 / scale
    limited = False
    if samples.max() > highest_sample - amplitude or samples.min() < -1 + amplitude:
        # Limit only the addition, using the tightest headroom across channels.
        upper = highest_sample - samples.max(axis=1)
        lower = -1 - samples.min(axis=1)
        limited = bool(np.any((delta > upper) | (delta < lower)))
        np.clip(delta, lower, upper, out=delta)
    samples += delta[:, None]
    return bool(np.any(delta)), limited, False


def _write_marked(audio, output, cycle, result):
    hop = audio.samplerate // HOPS_PER_SECOND
    tones = _tone_bank(audio.samplerate, hop)
    scale = 2 ** (15 if audio.subtype == "PCM_16" else 23)
    buffer = np.empty((32 * hop, audio.channels), dtype=np.float64)
    frames_written = hops = changed_hops = limited_hops = quiet_hops = 0
    while True:
        block = audio.read(out=buffer)
        if not len(block):
            break
        for start in range(0, len(block), hop):
            samples = block[start : start + hop]
            bank = tones if len(samples) == hop else _tone_bank(audio.samplerate, len(samples))
            changed, limited, quiet = _mix_hop(samples, bank[cycle[hops % len(cycle)]], scale)
            changed_hops += int(changed)
            limited_hops += int(limited)
            quiet_hops += int(quiet)
            hops += 1
        output.write(block)
        frames_written += len(block)
    if frames_written != result["source_frames"]:
        raise AudioError("INVALID_AUDIO", "The source frame count changed between decoding passes.")
    result.update(
        low_energy_hops=quiet_hops,
        erased_hops=hops - changed_hops,
        marked_hops=changed_hops,
        clipping_prevention_events=limited_hops,
        complete_cycles_embedded=frames_written // (hop * len(cycle)),
    )


def _publish(staged, destination):
    # Both operations fail atomically if another writer has claimed the destination.
    if os.name == "nt":
        os.rename(staged, destination)
    else:
        os.link(staged, destination)


def watermark_audio(input_path, output_path, profile=PROFILE, *, verify=False):
    """Write a new WAV or FLAC. With verify=True, require blind detection before publication."""
    result = {
        "profile_version": profile,
        "output_published": False,
        "verification_status": "not_requested" if not verify else "not_run",
    }
    staged = None
    try:
        require_profile(profile)
        destination = Path(output_path)
        with open_audio(input_path) as audio:
            frames = _decoded_count(audio)
            rate = audio.samplerate
            result.update(
                source_frames=frames, sample_rate=rate, channel_count=audio.channels,
                source_duration_seconds=frames / rate, required_minimum_seconds=MIN_SECONDS,
            )
            length = extension_length(frames, rate)
            cycle = build_cycle(length)
            result.update(
                design_duration_seconds=min(frames, DESIGN_LIMIT_SECONDS * rate) / rate,
                extension_symbol_count=length, cycle_symbol_count=len(cycle),
            )
            file_format = OUTPUT_FORMATS.get(destination.suffix.lower())
            if file_format is None:
                raise AudioError("UNSUPPORTED_AUDIO", "Choose .wav or .flac for the output file.")
            if os.path.lexists(destination):
                raise AudioError("OUTPUT_EXISTS", "Choose a new output path. The destination already exists.")
            with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".fh-v1-", delete=False) as temp:
                staged = Path(temp.name)
            with sf.SoundFile(staged, "w", rate, audio.channels, audio.subtype, format=file_format) as output:
                skipped_tags = []
                for name, value in audio.copy_metadata().items():
                    try:
                        setattr(output, name, value)
                    except sf.SoundFileError:
                        skipped_tags.append(name)
                if skipped_tags:
                    result["omitted_metadata_fields"] = skipped_tags
                _write_marked(audio, output, cycle, result)

        with open_audio(staged) as check:
            if (check.frames, check.samplerate, check.channels) != (frames, rate, result["channel_count"]):
                raise AudioError("OUTPUT_ERROR", "The encoded file failed its format and frame-count check.")
        if not result["marked_hops"]:
            result.update(status="degraded", error_code="NO_EMBEDDABLE_SIGNAL",
                          explanation="Every hop was erased by low energy or available headroom.")
            return result
        if verify:
            from .detector import detect_audio_watermark

            detection = detect_audio_watermark(staged, profile)
            result["verification_status"] = detection["status"]
            if detection["status"] != "MARKER_DETECTED":
                result.update(status="degraded", error_code="VERIFICATION_FAILED",
                              explanation="The blind detector could not verify the encoded marker.")
                return result
        _publish(staged, destination)
        result.update(status="success", output_published=True, output_duration_seconds=frames / rate)
    except AudioError as exc:
        result.update(status="error" if exc.code == "OUTPUT_ERROR" else "rejected",
                      error_code=exc.code, explanation=str(exc))
    except FileExistsError:
        result.update(status="rejected", error_code="OUTPUT_EXISTS",
                      explanation="Choose a new output path. The destination already exists.")
    except (OSError, sf.SoundFileError) as exc:
        result.update(status="error", error_code="OUTPUT_ERROR", explanation=str(exc))
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)
    return result
