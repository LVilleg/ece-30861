"""Blind FH-v1 recognition using overlapping Hann windows and ordered symbols."""

from dataclasses import dataclass

import numpy as np
import soundfile as sf

from .protocol import CORE, EXTENSION, FREQUENCIES, PROFILE, AudioError, open_audio, require_profile


# One analysis step is 20 ms, one symbol is five steps, one frame is 128 symbols.
STEPS_PER_HOP = 5
FRAME_STEPS = 128 * STEPS_PER_HOP
CORE_STEPS = 64 * STEPS_PER_HOP
OFFSET_LIMIT = 64
THRESHOLD_PROFILE = "fh-v1-trial-1"
SYNC_MIN = 12
MARKER_MIN = 39
EXTENSION_MIN = 48
PAIR_SYNC_MIN = 10
PAIR_MARKER_MIN = 32
PAIR_MAX_ERRORS = 4


def _decisions(windows, taper, bins):
    """Estimate each tone relative to nearby frequencies and stationary carriers."""
    magnitude = np.abs(np.fft.rfft(windows * taper, axis=1))
    magnitude *= 2 / taper.sum()
    tones = magnitude[:, bins]
    # Reference bins lie 50, 100 and 150 Hz away from the expected carrier.
    neighborhood = magnitude[:, bins[:, None] + np.array([-9, -6, -3, 3, 6, 9])]
    background = np.median(neighborhood, axis=2)
    if len(windows) >= 25:
        # A steady musical partial should not win every hop. Hopping symbols
        # generally leave each bin empty for most of this local analysis block.
        background = np.maximum(background, np.quantile(tones, 0.25, axis=0))
    prominence = tones / np.maximum(background, 0.000015)
    ranking = np.argsort(prominence, axis=1)
    rows = np.arange(len(windows))
    winner = ranking[:, -1]
    first = prominence[rows, winner]
    second = prominence[rows, ranking[:, -2]]
    decisive = (first >= 2.5) & (first >= 1.30 * second)
    symbols = np.where(decisive, winner, -1).astype(np.int8)
    return symbols, np.log1p(first).astype(np.float32)


def _counts(observed, expected):
    matches = int(np.count_nonzero(observed == expected))
    decided = int(np.count_nonzero(observed >= 0))
    total = len(expected)
    return {
        "matches": matches, "errors": decided - matches, "erasures": total - decided,
        "coverage": decided / total, "score_all": matches / total,
        "score_observed": matches / decided if decided else None,
    }


@dataclass
class _Candidate:
    offset: int  # steps from the beginning of this recording
    sync: dict
    marker: dict
    strength: float
    symbols: np.ndarray
    extension: dict | None = None
    block: int | None = None

    def rank(self):
        return (self.has_core(), self.can_combine(), self.sync["matches"] + self.marker["matches"],
                self.marker["matches"], self.strength)

    def has_core(self):
        return self.sync["matches"] >= SYNC_MIN and self.marker["matches"] >= MARKER_MIN

    def can_combine(self):
        return (self.sync["matches"] >= PAIR_SYNC_MIN and self.marker["matches"] >= PAIR_MARKER_MIN
                and self.sync["errors"] + self.marker["errors"] <= PAIR_MAX_ERRORS)


def _frame_gap(previous, current):
    """Recover elapsed whole frames, allowing missing frames and small timing errors."""
    distance = current - previous
    periods = round(distance / FRAME_STEPS)
    if periods > 0 and abs(distance - periods * FRAME_STEPS) <= 3 + periods:
        return periods
    return None


class _CoreSearch:
    def __init__(self):
        self.core = np.asarray(CORE, dtype=np.int8)
        self.blocks = np.asarray(EXTENSION, dtype=np.int8).reshape(16, 64)
        self.symbols = np.empty(0, dtype=np.int8)
        self.strengths = np.empty(0, dtype=np.float32)
        self.base = 0
        self.best = None
        self.confirmed = None
        self.pending = None
        self.offsets = []
        self.core_count = 0
        self.strong_count = 0
        self.extension_count = 0
        self.best_extension = None
        self.last_core = None
        self.last_block = None
        self.length_classes = {1, 2, 4, 8, 16}
        self.pair_evidence = None
        self.partial = False

    def _confirm(self, candidate):
        if self.confirmed is None or candidate.rank() > self.confirmed.rank():
            self.confirmed = candidate

    def _compare_pair(self, previous, current):
        if _frame_gap(previous.offset, current.offset) is None:
            return
        # A second frame can fill pauses at different symbol positions. A
        # disagreement between two decided symbols counts as an erasure.
        a, b = previous.symbols, current.symbols
        merged = np.where(a < 0, b, np.where((b < 0) | (a == b), a, -1))
        sync = _counts(merged[:16], self.core[:16])
        marker = _counts(merged[16:], self.core[16:])
        if sync["matches"] < SYNC_MIN or marker["matches"] < MARKER_MIN:
            return
        self._confirm(previous)
        self._confirm(current)
        if self.pair_evidence is None or marker["matches"] > self.pair_evidence["marker"]["matches"]:
            self.pair_evidence = {"offsets": [previous.offset / 50, current.offset / 50],
                                  "sync": sync, "marker": marker}

    def _record(self, candidate):
        if self.last_core is not None:
            self._compare_pair(self.last_core, candidate)
        self.last_core = candidate
        self.core_count += 1
        self.strong_count += int(candidate.has_core())
        if len(self.offsets) < OFFSET_LIMIT:
            self.offsets.append(candidate.offset / 50)
        if candidate.block is None:
            return
        if candidate.has_core():
            self._confirm(candidate)
        self.extension_count += 1
        if self.best_extension is None or candidate.extension["matches"] > self.best_extension["matches"]:
            self.best_extension = candidate.extension
        self.length_classes = {b for b in self.length_classes if candidate.block < b}
        if self.last_block is not None:
            old_offset, old_block = self.last_block
            gap = _frame_gap(old_offset, candidate.offset)
            self.length_classes = {b for b in self.length_classes
                                   if gap is not None and (old_block + gap) % b == candidate.block}
        self.last_block = candidate.offset, candidate.block

    def _consider(self, start):
        selected = slice(start, start + CORE_STEPS, STEPS_PER_HOP)
        received = self.symbols[selected]
        correct = received == self.core
        candidate = _Candidate(self.base + start, _counts(received[:16], self.core[:16]),
                               _counts(received[16:], self.core[16:]),
                               float(self.strengths[selected][correct].sum()), received.copy())
        if self.best is None or candidate.rank() > self.best.rank():
            self.best = candidate
        if not (candidate.has_core() or candidate.can_combine()):
            return
        extension = self.symbols[start + CORE_STEPS:start + FRAME_STEPS:STEPS_PER_HOP]
        if len(extension):
            votes = (extension == self.blocks[:, :len(extension)]).sum(axis=1)
            block = int(votes.argmax())
            # Keep a 64-symbol denominator on excerpts; missing tail symbols are erasures.
            observed = np.full(64, -1, dtype=np.int8)
            observed[:len(extension)] = extension
            unique = np.count_nonzero(votes == votes[block]) == 1
            if len(extension) == 64 and votes[block] >= EXTENSION_MIN:
                candidate.block = block
            candidate.extension = dict(_counts(observed, self.blocks[block]),
                                       block_index=block if unique else None, analyzed_hops=len(extension),
                                       core_offset_seconds=candidate.offset / 50,
                                       recognized=candidate.block is not None)
        # Several window phases can describe one core; keep only its best alignment.
        if self.pending and candidate.offset - self.pending.offset > STEPS_PER_HOP:
            self._record(self.pending)
            self.pending = None
        if self.pending is None or candidate.rank() > self.pending.rank():
            self.pending = candidate

    def _scan(self, starts):
        if starts <= 0:
            return
        view = np.lib.stride_tricks.sliding_window_view(self.symbols, CORE_STEPS - 4)
        observed = view[:starts, ::STEPS_PER_HOP]
        sync = (observed[:, :16] == self.core[:16]).sum(axis=1)
        marker = (observed[:, 16:] == self.core[16:]).sum(axis=1)
        qualified = np.flatnonzero((sync >= PAIR_SYNC_MIN) & (marker >= PAIR_MARKER_MIN))
        self.partial |= bool(np.any((sync >= 8) & (marker >= 24)))
        self._check_fragments(observed[:, :16])
        # Keep the strongest rejected alignment for diagnostics, too.
        best = int(np.argmax((sync + marker) * 64 + marker))
        for start in np.union1d(qualified, [best]):
            self._consider(int(start))
        self.base += starts
        self.symbols = self.symbols[starts:]
        self.strengths = self.strengths[starts:]

    def _check_fragments(self, observed):
        # A cropped boundary may contain only part of the marker or its sync.
        if not self.partial:
            self.partial = any(np.any((observed == part).sum(axis=1) >= 13)
                               for part in self.core.reshape(4, 16))

    def add(self, symbols, strengths):
        self.symbols = np.concatenate((self.symbols, symbols))
        self.strengths = np.concatenate((self.strengths, strengths))
        self._scan(len(self.symbols) - FRAME_STEPS + 1)

    def finish(self, total_steps):
        # The end of a clip can contain a complete core with a partial extension.
        self._scan(total_steps - CORE_STEPS + 1 - self.base)
        if len(self.symbols) >= 76:
            tail = np.lib.stride_tricks.sliding_window_view(self.symbols, 76)
            self._check_fragments(tail[:, ::STEPS_PER_HOP])
        if self.pending:
            self._record(self.pending)

    def report(self, frames, rate, active_samples):
        total_steps = frames // (rate // 50)
        self.finish(total_steps)
        if total_steps < CORE_STEPS:
            status = "INSUFFICIENT_AUDIO"
            explanation = "A complete FH-v1 core requires 6.4 seconds of audio."
        elif self.core_count:
            # A crop can contain just one full core and no full extension.
            first = round(self.offsets[0] * 50)
            only_core_fits = first < FRAME_STEPS - 2 and total_steps + 2 < first + FRAME_STEPS
            if only_core_fits and self.best.has_core():
                self._confirm(self.best)
            if self.confirmed is not None and self.length_classes:
                status = "MARKER_DETECTED"
                explanation = "The ordered FH-v1 tones met the experimental recognition thresholds."
                self.best = self.confirmed
            else:
                status = "INCONCLUSIVE"
                explanation = "The core and extension evidence did not establish a consistent FH-v1 sequence."
        elif active_samples < frames * 0.05:
            status = "INCONCLUSIVE"
            explanation = "Too little signal was present for a reliable negative result."
        elif self.partial or total_steps < FRAME_STEPS:
            status = "INCONCLUSIVE"
            explanation = "The recording yielded partial evidence or may omit a complete aligned core."
        else:
            status = "MARKER_NOT_FOUND"
            explanation = "The search did not find the supported FH-v1 sequence."
        marker = self.best.marker if self.best else None
        inferred = None
        if self.extension_count >= 2 and len(self.length_classes) == 1:
            inferred = 64 * next(iter(self.length_classes))
        return {
            "status": status, "profile_version": PROFILE, "detection_threshold_profile": THRESHOLD_PROFILE,
            "analyzed_duration_seconds": frames / rate, "cores_found": self.core_count,
            "strong_cores_found": self.strong_count, "extension_blocks_found": self.extension_count,
            "candidate_offsets": self.offsets, "repeated_core_evidence": self.pair_evidence,
            "candidate_offsets_truncated": len(self.offsets) < self.core_count,
            "best_candidate_offset_seconds": self.best.offset / 50 if self.best else None,
            "sync": self.best.sync if self.best else None, "marker": marker,
            "extension": self.best_extension or (self.best.extension if self.best else None),
            "marker_match_score": marker["score_all"] if marker else None,
            "observation_coverage": marker["coverage"] if marker else None,
            "erasure_count": marker["erasures"] if marker else None,
            "inferred_length_class": inferred, "explanation": explanation,
        }


def _analyze(audio):
    rate = audio.samplerate
    step = rate // 50
    taper = np.hanning(3 * step).astype(np.float32)
    bins = np.rint(np.array(FREQUENCIES) * len(taper) / rate).astype(int)
    search = _CoreSearch()
    tail = np.empty(0, dtype=np.float32)
    frames = active = 0
    for samples in audio.blocks(blocksize=256 * step, dtype="float32", always_2d=True):
        # The common in-phase marker survives an ordinary stereo downmix.
        mono = samples.mean(axis=1) if samples.shape[1] == 2 else samples[:, 0]
        active += int(np.count_nonzero(np.abs(mono) >= 0.0001))
        # Center the first 60 ms analysis window at the first hop's midpoint.
        data = np.concatenate((tail, mono[step:] if frames == 0 else mono))
        frames += len(samples)
        if len(data) < len(taper):
            tail = data
            continue
        windows = np.lib.stride_tricks.sliding_window_view(data, len(taper))[::step]
        search.add(*_decisions(windows, taper, bins))
        tail = data[len(windows) * step:]
    if frames != audio.frames:
        raise AudioError("INVALID_AUDIO", "The decoded sample count disagrees with the audio stream.")
    return search.report(frames, rate, active)


def detect_audio_watermark(input_path, profile=PROFILE):
    """Search decoded audio for FH-v1 and return JSON-serializable evidence."""
    try:
        require_profile(profile)
        with open_audio(input_path) as audio:
            return _analyze(audio)
    except AudioError as exc:
        return {"status": exc.code, "profile_version": profile, "explanation": str(exc)}
    except (OSError, sf.SoundFileError) as exc:
        return {"status": "INVALID_AUDIO", "profile_version": profile, "explanation": str(exc)}
