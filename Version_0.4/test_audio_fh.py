"""FH-v1 protocol vectors, file contracts and signal-level regressions.

Set ECE30861_LONG_AUDIO_TESTS=1 to exercise the disk-backed long recordings.
"""

import hashlib
import os
from pathlib import Path
import tempfile
import tracemalloc
import unittest

import numpy as np
import soundfile as sf

from audio_fh import detect_audio_watermark, watermark_audio
from audio_fh.protocol import CORE, EXTENSION, build_cycle, extension_length


# Generated independently with .NET SHA256 and explicit big-endian counters.
SYNC = "6615157332321344"
MARKER = "433372773215656560511501465456723326722727367653"
FIRST_EXTENSION = "7025563405447562266704647217440245151417254261665406442760736757"
EXTENSION_DIGEST = "13c210e8f155dedcdc78c0ccc497bfff92bf5534bd746621a89918dafa9e3ee5"


def write_carrier(path, frames, rate, channels=1, subtype="PCM_16"):
    """Integer-period carrier well outside the watermark band, written in blocks."""
    time = np.arange(rate) / rate
    carrier = 0.20 * np.sin(2 * np.pi * 220 * time)
    if channels == 2:
        carrier = np.column_stack([carrier, -0.75 * carrier])
    with sf.SoundFile(path, "w", rate, channels, subtype=subtype) as stream:
        for _ in range(frames // rate):
            stream.write(carrier)
        stream.write(carrier[:frames % rate])


def copy_clip(source, target, start, frames):
    with sf.SoundFile(source) as stream:
        stream.seek(start)
        sf.write(target, stream.read(frames), stream.samplerate, subtype=stream.subtype)


def observed_symbol(stream, hop_index):
    """Independent FFT demodulation of one clean test hop at a known position."""
    hop_size = stream.samplerate // 10
    stream.seek(hop_index * hop_size)
    samples = stream.read(hop_size, always_2d=True).mean(axis=1)
    power = np.abs(np.fft.rfft(samples * np.hanning(hop_size))) ** 2
    # A 100 ms transform places the eight carriers at bins 300, 360, ..., 720.
    energy = power[300:721:60]
    if np.max(energy) < 1e-5:
        raise AssertionError(f"No tone at hop {hop_index}")
    return int(np.argmax(energy))


class ProtocolTests(unittest.TestCase):
    def test_portable_vectors_and_frame_layout(self):
        core = tuple(int(symbol) for symbol in SYNC + MARKER)
        extension = tuple(EXTENSION)
        self.assertEqual(tuple(CORE), core)
        self.assertEqual(extension[:64], tuple(map(int, FIRST_EXTENSION)))
        self.assertEqual(hashlib.sha256(bytes(extension)).hexdigest(), EXTENSION_DIGEST)
        for length in (64, 128, 256, 512, 1024):
            with self.subTest(length=length):
                expected = []
                for offset in range(0, length, 64):
                    expected.extend(core)
                    expected.extend(extension[offset:offset + 64])
                self.assertEqual(list(build_cycle(length)), expected)

    def test_size_by_complete_hops(self):
        for rate in (44100, 48000):
            for seconds, length in ((30, 64), (60, 128), (120, 256), (300, 512),
                                    (600, 1024), (1200, 1024), (3600, 1024)):
                self.assertEqual(extension_length(seconds * rate, rate), length)
            for boundary in (128, 256, 512, 1024):
                frames = 4 * boundary * (rate // 10)
                self.assertEqual(extension_length(frames - 1, rate), boundary // 2)
                self.assertEqual(extension_length(frames, rate), boundary)
            for delta in (-1, 0, 1):
                self.assertEqual(extension_length(600 * rate + delta, rate), 1024)


class AudioFileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.source = self.folder / "source.wav"
        self.output = self.folder / "marked.wav"
        self.clip = self.folder / "clip.wav"

    def test_source_duration_boundaries(self):
        for rate in (44100, 48000):
            for channels in (1, 2):
                for delta in (-1, 0, 1):
                    with self.subTest(rate=rate, channels=channels, delta=delta):
                        frames = rate * 30 + delta
                        write_carrier(self.source, frames, rate, channels)
                        source_hash = hashlib.sha256(self.source.read_bytes()).digest()
                        self.output.unlink(missing_ok=True)
                        result = watermark_audio(self.source, self.output)
                        self.assertEqual(hashlib.sha256(self.source.read_bytes()).digest(), source_hash)
                        self.assertAlmostEqual(result["source_duration_seconds"], frames / rate)
                        if delta < 0:
                            self.assertEqual(result["error_code"], "SOURCE_TOO_SHORT")
                            self.assertFalse(self.output.exists())
                        else:
                            self.assertEqual(result["status"], "success", result)
                            with sf.SoundFile(self.output) as stream:
                                self.assertEqual((len(stream), stream.samplerate, stream.channels),
                                                 (frames, rate, channels))

    def test_failed_write_preserves_existing_destination_and_source(self):
        write_carrier(self.source, 30 * 48000, 48000)
        existing = b"previous output"
        self.output.write_bytes(existing)
        result = watermark_audio(self.source, self.output)
        self.assertEqual(result["error_code"], "OUTPUT_EXISTS")
        self.assertEqual(self.output.read_bytes(), existing)
        source_hash = hashlib.sha256(self.source.read_bytes()).digest()
        result = watermark_audio(self.source, self.source)
        self.assertNotIn(result["status"], ("success", "degraded"))
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).digest(), source_hash)

    def test_malformed_and_unsupported_audio(self):
        for content in (b"not a WAV file", b"RIFF"):
            self.source.write_bytes(content)
            self.assertEqual(detect_audio_watermark(self.source)["status"], "INVALID_AUDIO")
            self.assertEqual(watermark_audio(self.source, self.output)["error_code"], "INVALID_AUDIO")
        write_carrier(self.source, 31 * 44100, 44100)
        # Header declares 31 seconds, but only 29 seconds of sample frames remain.
        with self.source.open("r+b") as stream:
            stream.truncate(self.source.stat().st_size - 2 * 44100 * 2)
        result = watermark_audio(self.source, self.output)
        self.assertNotIn(result["status"], ("success", "degraded"))
        self.assertFalse(self.output.exists())
        write_carrier(self.source, 30 * 8000, 8000)
        self.assertEqual(detect_audio_watermark(self.source)["status"], "UNSUPPORTED_AUDIO")
        self.assertEqual(watermark_audio(self.source, self.output)["error_code"], "UNSUPPORTED_AUDIO")

    def test_emitted_tone_order_through_cycle_wrap(self):
        rate = 48000
        write_carrier(self.source, 30 * rate + 37, rate, 2)
        result = watermark_audio(self.source, self.output)
        self.assertEqual(result["status"], "success", result)
        self.assertEqual(result["complete_cycles_embedded"], 2)
        expected = list(map(int, SYNC + MARKER + FIRST_EXTENSION))
        with sf.SoundFile(self.output) as stream:
            actual = [observed_symbol(stream, index) for index in range(300)]
        self.assertEqual(actual, [expected[index % 128] for index in range(300)])

    def test_flac_streaminfo_must_agree_with_decoded_frames(self):
        rate = 44100
        original_frames = 30 * rate + 100
        source = self.folder / "original.flac"
        write_carrier(source, original_frames, rate)
        original = bytearray(source.read_bytes())
        sample_fields = int.from_bytes(original[18:26], "big")
        count_mask = (1 << 36) - 1
        self.assertEqual(sample_fields & count_mask, original_frames)
        for declared, expected in ((30 * rate, "INVALID_AUDIO"),
                                   (30 * rate - 1, "INVALID_AUDIO"),
                                   (original_frames + 1, "INVALID_AUDIO"),
                                   (0, "UNSUPPORTED_AUDIO")):
            with self.subTest(declared=declared):
                # Rewrite only the 36-bit sample count. Every audio frame stays intact.
                original[18:26] = ((sample_fields & ~count_mask) | declared).to_bytes(8, "big")
                source.write_bytes(original)
                result = watermark_audio(source, self.output)
                self.assertEqual(result["error_code"], expected, result)
                self.assertFalse(self.output.exists())
                self.assertEqual(detect_audio_watermark(source)["status"], expected)

    def test_quiet_hops_headroom_and_stereo_downmix(self):
        rate = 48000
        write_carrier(self.source, 30 * rate, rate, 2)
        samples, _ = sf.read(self.source, dtype="int16")
        samples[:rate] = 0
        samples[rate:2 * rate:2, 0] = 32767
        samples[rate + 1:2 * rate:2, 0] = -32768
        sf.write(self.source, samples, rate)
        result = watermark_audio(self.source, self.output)
        self.assertEqual(result["status"], "success", result)
        self.assertGreaterEqual(result["low_energy_hops"], 10)
        self.assertGreater(result["clipping_prevention_events"], 0)
        marked, _ = sf.read(self.output, dtype="int16")
        self.assertTrue(np.all(marked[:rate] == 0))
        delta = marked.astype(np.int32) - samples
        # The trial peak is -45 dBFS. Allow two 16-bit quantization steps.
        bound = 32768 * 10 ** (-45 / 20) + 2
        self.assertLessEqual(np.abs(delta).max(), bound)
        work = delta[2 * rate:]
        self.assertGreater(np.abs(work).max(), 1)
        self.assertLessEqual(np.abs(work[:, 0] - work[:, 1]).max(), 1)
        # Mono downmix and a 12 dB level reduction preserve the in-phase tone.
        sf.write(self.clip, marked.astype(float).mean(axis=1) / 131072, rate)
        self.assertEqual(detect_audio_watermark(self.clip)["status"], "MARKER_DETECTED")

    def test_blind_detection_in_lossless_roundtrip_and_short_crop(self):
        rate = 44100
        source = self.folder / "original.flac"
        output = self.folder / "marked.flac"
        write_carrier(source, 30 * rate, rate, 2, subtype="PCM_24")
        result = watermark_audio(source, output, verify=True)
        self.assertEqual(result["status"], "success", result)
        info = sf.info(output)
        self.assertEqual((info.format, info.subtype, info.frames), ("FLAC", "PCM_24", 30 * rate))
        full = detect_audio_watermark(output)
        self.assertEqual(full["status"], "MARKER_DETECTED", full)
        self.assertGreaterEqual(full["cores_found"], 2)
        self.assertGreaterEqual(full["extension_blocks_found"], 2)
        self.assertEqual(full["inferred_length_class"], 64)
        # Core starts about 0.46 s into this 12 s clip, between search grid points.
        crop = self.folder / "excerpt.flac"
        copy_clip(output, crop, 12 * rate + rate // 3 + 197, 12 * rate)
        result = detect_audio_watermark(crop)
        self.assertEqual(result["status"], "MARKER_DETECTED", result)
        self.assertEqual(result["inferred_length_class"], None)
        marker = result["marker"]
        self.assertEqual(marker["matches"] + marker["errors"] + marker["erasures"], 48)
        self.assertEqual(marker["coverage"], (48 - marker["erasures"]) / 48)
        self.assertEqual(marker["score_all"], marker["matches"] / 48)

    def test_clean_controls_and_silence(self):
        rate = 48000
        # Unmarked audio containing a strong in-bank tone and broadband noise.
        times = np.arange(rate * 15) / rate
        noise = np.random.default_rng(30861).normal(0.0, 0.025, len(times))
        sf.write(self.source, 0.1 * np.sin(2 * np.pi * 4800 * times) + noise, rate)
        result = detect_audio_watermark(self.source)
        self.assertEqual(result["status"], "MARKER_NOT_FOUND", result)
        sf.write(self.source, np.zeros(rate * 30), rate)
        result = watermark_audio(self.source, self.output, verify=True)
        self.assertEqual(result["status"], "degraded", result)
        self.assertFalse(result["output_published"])
        self.assertFalse(self.output.exists())
        self.assertEqual(detect_audio_watermark(self.source)["status"], "INCONCLUSIVE")
        copy_clip(self.source, self.clip, rate, 3 * rate)
        self.assertEqual(detect_audio_watermark(self.clip)["status"], "INSUFFICIENT_AUDIO")

    def test_partial_marker_does_not_score_as_complete(self):
        rate = 48000
        write_carrier(self.source, 30 * rate, rate)
        self.assertEqual(watermark_audio(self.source, self.output)["status"], "success")
        with sf.SoundFile(self.output) as stream:
            snippet = stream.read(8 * rate)
        # Leave sync and the first 16 of 48 marker symbols, erase the rest.
        snippet[32 * (rate // 10):] = 0
        sf.write(self.clip, snippet, rate)
        result = detect_audio_watermark(self.clip)
        self.assertEqual(result["status"], "INCONCLUSIVE", result)
        self.assertLess(result["marker_match_score"], 0.8)
        self.assertLess(result["observation_coverage"], 0.8)

    def test_complementary_erasures_need_two_distinct_cores(self):
        rate = 44100
        hop = rate // 10
        write_carrier(self.source, 30 * rate, rate)
        self.assertEqual(watermark_audio(self.source, self.output)["status"], "success")
        with sf.SoundFile(self.output) as stream:
            clip = stream.read((128 + 80) * hop)
        for frame, residue in enumerate((0, 2)):
            start = frame * 128 * hop
            # Erase 4 of 16 sync symbols and 12 of 48 marker symbols; use
            # different positions in each frame. Remove the extension evidence.
            for symbol in range(residue, 64, 4):
                clip[start + symbol * hop:start + (symbol + 1) * hop] = 0
            clip[start + 64 * hop:start + 128 * hop] = 0
            sf.write(self.clip, clip[start:start + 80 * hop], rate)
            one = detect_audio_watermark(self.clip)
            self.assertEqual(one["status"], "INCONCLUSIVE", one)
            self.assertLess(one["marker"]["matches"], 39)
        sf.write(self.clip, clip, rate)
        both = detect_audio_watermark(self.clip)
        self.assertEqual(both["status"], "MARKER_DETECTED", both)
        self.assertEqual(both["strong_cores_found"], 0)
        self.assertEqual(both["extension_blocks_found"], 0)
        evidence = both["repeated_core_evidence"]
        first, second = evidence["offsets"]
        self.assertAlmostEqual(second - first, 12.8, delta=0.1)
        self.assertGreaterEqual(evidence["sync"]["matches"], 12)
        self.assertGreaterEqual(evidence["marker"]["matches"], 39)

    def test_conflicting_extension_order_is_inconclusive(self):
        rate = 44100
        frame = 128 * (rate // 10)
        write_carrier(self.source, 103 * rate, rate)
        result = watermark_audio(self.source, self.output)
        self.assertEqual(result["extension_symbol_count"], 256)
        # Adjacent extension blocks E3 and E1 violate every supported cycle.
        with sf.SoundFile(self.output) as stream:
            stream.seek(3 * frame)
            block3 = stream.read(frame)
            stream.seek(frame)
            block1 = stream.read(frame)
        sf.write(self.clip, np.concatenate((block3, block1)), rate)
        result = detect_audio_watermark(self.clip)
        self.assertEqual(result["status"], "INCONCLUSIVE", result)
        self.assertEqual(result["extension_blocks_found"], 2)
        self.assertIsNone(result["inferred_length_class"])

    @unittest.skipUnless(os.getenv("ECE30861_LONG_AUDIO_TESTS") == "1",
                         "set ECE30861_LONG_AUDIO_TESTS=1 to exercise full-length files")
    def test_long_encodes_and_post_cap_signal(self):
        rate = 44100
        for seconds, extra in ((600, -1), (600, 0), (600, 1), (1200, 0), (3600, 0)):
            with self.subTest(seconds=seconds, extra=extra):
                frames = seconds * rate + extra
                write_carrier(self.source, frames, rate)
                self.output.unlink(missing_ok=True)
                tracemalloc.start()
                try:
                    result = watermark_audio(self.source, self.output)
                    _, peak = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                self.assertEqual(result["status"], "success", result)
                self.assertLess(peak, 160 * 1024 * 1024)
                self.assertEqual(sf.info(self.output).frames, frames)
                self.assertAlmostEqual(result["design_duration_seconds"], min(600, frames / rate))
                self.assertEqual(result["extension_symbol_count"], 1024)
                self.assertEqual(result["cycle_symbol_count"], 2048)
                self.assertEqual(result["complete_cycles_embedded"], (frames // (rate // 10)) // 2048)
                if seconds > 600:
                    start = (seconds - 25) * rate + rate // 7
                    copy_clip(self.output, self.clip, start, 24 * rate)
                    late = detect_audio_watermark(self.clip)
                    self.assertEqual(late["status"], "MARKER_DETECTED", late)
                    cycle = build_cycle(1024)
                    with sf.SoundFile(self.output) as stream:
                        for hop in (6000, 6144, seconds * 10 - 1):
                            self.assertEqual(observed_symbol(stream, hop), cycle[hop % 2048])
                if seconds == 1200:
                    tracemalloc.start()
                    try:
                        full = detect_audio_watermark(self.output)
                        _, peak = tracemalloc.get_traced_memory()
                    finally:
                        tracemalloc.stop()
                    self.assertEqual(full["status"], "MARKER_DETECTED", full)
                    self.assertEqual(full["inferred_length_class"], 1024)
                    self.assertLess(peak, 160 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
