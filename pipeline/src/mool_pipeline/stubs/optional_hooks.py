"""Documented extension stubs for consented STT and optional local LLM rephrasing."""

from __future__ import annotations

import os


def transcribe_consented_audio(audio_path: str, citizen_consent_granted: bool) -> str:
    """Stub for faster-whisper / AI4Bharat IndicConformer STT; requires explicit consent."""
    if not citizen_consent_granted:
        raise PermissionError("Explicit citizen consent is required before audio transcription.")
    if os.environ.get("MOOL_ENABLE_CONSENTED_STT", "false").lower() != "true":
        raise NotImplementedError(
            "STT is disabled by default (MOOL_ENABLE_CONSENTED_STT=false). "
            f"Extension point ready for: {audio_path}"
        )
    raise NotImplementedError("STT backend not configured in pilot.")


def rephrase_with_local_llm(deterministic_summary: str, cited_ids: list[str]) -> str:
    """Optional Ollama rephraser; OFF by default and never decides root causes or numbers."""
    if os.environ.get("MOOL_ENABLE_LLM_NARRATION", "false").lower() != "true":
        return deterministic_summary
    raise NotImplementedError(
        f"Local Ollama narration stub invoked for {len(cited_ids)} citations; "
        "deterministic narration remains authoritative."
    )
