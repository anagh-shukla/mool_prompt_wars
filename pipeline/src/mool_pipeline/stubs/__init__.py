"""Optional feature-flagged stubs (OFF by default)."""

from mool_pipeline.stubs.optional_hooks import (
    rephrase_with_local_llm,
    transcribe_consented_audio,
)

__all__ = ["rephrase_with_local_llm", "transcribe_consented_audio"]
