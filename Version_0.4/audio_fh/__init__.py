"""Encode and detect the ECE30861 FH-v1 signal watermark in WAV and FLAC."""

from .detector import detect_audio_watermark
from .encoder import watermark_audio

__all__ = ["watermark_audio", "detect_audio_watermark"]
