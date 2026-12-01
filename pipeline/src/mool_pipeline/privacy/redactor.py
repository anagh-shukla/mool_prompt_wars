"""PII redaction using Microsoft Presidio + custom Indian & Devanagari recognizers."""

from __future__ import annotations

import hashlib
import hmac
import re
import unicodedata
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any, ClassVar

import spacy
from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerResult
from presidio_analyzer.nlp_engine import NlpArtifacts, NlpEngine
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

_VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)


def verhoeff_checksum_valid(digits: str) -> bool:
    """Validate 12-digit Aadhaar checksum using the Verhoeff algorithm."""
    clean = re.sub(r"\D", "", digits.translate(_DEVANAGARI_DIGITS))
    if len(clean) != 12 or clean[0] in ("0", "1"):
        return False
    c = 0
    for i, ch in enumerate(reversed(clean)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[i % 8][int(ch)]]
    return c == 0


def normalize_text(text: str) -> str:
    """Apply Unicode NFC normalization and collapse redundant whitespace."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def tokenize_complainant(raw_identifier: str, salt: str) -> str:
    """Compute a salted HMAC-SHA256 one-way token for repeat detection."""
    cleaned = re.sub(r"\s+", "", raw_identifier.translate(_DEVANAGARI_DIGITS)).lower()
    if not cleaned:
        return "anon_empty"
    return hmac.new(salt.encode("utf-8"), cleaned.encode("utf-8"), hashlib.sha256).hexdigest()


class _OfflineRegexNlpEngine(NlpEngine):
    """Minimal offline NlpEngine so Presidio runs without external spaCy model downloads."""

    def __init__(self) -> None:
        self._nlp = spacy.blank("en")

    def is_loaded(self) -> bool:
        return True

    def load(self) -> None:
        return None

    def get_supported_entities(self) -> list[str]:
        return []

    def get_supported_languages(self) -> list[str]:
        return ["en", "hi"]

    def is_stopword(self, word: str, language: str) -> bool:
        return False

    def is_punct(self, word: str, language: str) -> bool:
        return word in {".", ",", "!", "?", ";", ":", "-", "(", ")", "।"}

    def process_text(self, text: str, language: str) -> NlpArtifacts:
        doc = self._nlp(text)
        return NlpArtifacts(
            entities=[],
            tokens=doc,
            tokens_indices=[t.idx for t in doc],
            lemmas=[t.text for t in doc],
            nlp_engine=self,
            language=language,
        )

    def process_batch(
        self,
        texts: Iterable[str],
        language: str,
        batch_size: int = 1,
        n_process: int = 1,
        **kwargs: Any,
    ) -> Iterator[tuple[str, NlpArtifacts]]:
        for text in texts:
            yield text, self.process_text(text, language)


class _AadhaarRecognizer(PatternRecognizer):
    """Custom Indian Aadhaar recognizer with Verhoeff checksum or explicit label boost."""

    PATTERNS: ClassVar[list[Pattern]] = [
        Pattern(
            name="aadhaar_12_digit",
            regex=r"(?<!\d)[2-9]\d{3}[\s\-]?\d{4}[\s\-]?\d{4}(?!\d)",
            score=0.65,
        ),
    ]

    def __init__(self) -> None:
        super().__init__(
            supported_entity="IN_AADHAAR",
            patterns=self.PATTERNS,
            context=["aadhaar", "aadhar", "uid", "आधार"],
            supported_language="en",
        )

    def validate_result(self, pattern_text: str) -> bool | None:
        return verhoeff_checksum_valid(pattern_text)


def _build_indian_recognizers() -> list[PatternRecognizer]:
    return [
        PatternRecognizer(
            supported_entity="IN_PHONE",
            patterns=[
                Pattern(
                    "in_mobile",
                    r"(?<!\d)(?:\+91[\s\-]?|0)?[6-9]\d{4}[\s\-]?\d{5}(?!\d)",
                    0.9,
                ),
            ],
            supported_language="en",
        ),
        _AadhaarRecognizer(),
        PatternRecognizer(
            supported_entity="IN_AADHAAR",
            patterns=[
                Pattern(
                    "aadhaar_labeled",
                    r"(?i)(?:aadhaar|aadhar|आधार)\s*(?:no\.?|number|नं\.?|संख्या)?\s*[:#-]?\s*\d{4}[\s\-]?\d{4}[\s\-]?\d{4}",
                    0.95,
                ),
            ],
            supported_language="en",
        ),
        PatternRecognizer(
            supported_entity="IN_PAN",
            patterns=[Pattern("pan", r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", 0.95)],
            supported_language="en",
        ),
        PatternRecognizer(
            supported_entity="IN_VOTER_ID",
            patterns=[Pattern("voter_id", r"\b[A-Z]{3}[0-9]{7}\b", 0.9)],
            supported_language="en",
        ),
        PatternRecognizer(
            supported_entity="IN_UPI",
            patterns=[
                Pattern(
                    "upi_id",
                    r"\b[a-zA-Z0-9.\-_]{2,64}@(?:upi|ybl|okicici|okaxis|okhdfcbank|oksbi|paytm|ibl|axl|apl|sbi|icici|hdfcbank)\b",
                    0.95,
                ),
            ],
            supported_language="en",
        ),
        PatternRecognizer(
            supported_entity="IN_EMAIL",
            patterns=[
                Pattern(
                    "email",
                    r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b",
                    0.95,
                ),
            ],
            supported_language="en",
        ),
        PatternRecognizer(
            supported_entity="IN_PERSON_NAME",
            patterns=[
                Pattern(
                    "honorific_en",
                    r"\b(?:Mr\.?|Mrs\.?|Ms\.?|Shri|Smt\.?|Km\.?)\s+[A-Z][a-z]{1,20}(?:\s+[A-Z][a-z]{1,20}){0,2}",
                    0.85,
                ),
                Pattern(
                    "relation_en",
                    r"\b(?:S/o|D/o|W/o|C/o)\s+[A-Z][a-z]{1,20}(?:\s+[A-Z][a-z]{1,20}){0,2}",
                    0.85,
                ),
                Pattern(
                    "honorific_hi",
                    r"(?:श्रीमान|श्रीमती|श्री|सुश्री|नाम)\s+[\u0900-\u097F]{2,20}(?:\s+[\u0900-\u097F]{2,20}){0,2}",
                    0.85,
                ),
            ],
            supported_language="en",
        ),
        PatternRecognizer(
            supported_entity="IN_ADDRESS",
            patterns=[
                Pattern(
                    "address_en",
                    r"(?i)\b(?:H\.?\s*No\.?|House\s*No\.?|Flat\s*No\.?|Plot\s*No\.?)\s*[:#-]?\s*[A-Z0-9/-]{1,12}\b",
                    0.85,
                ),
                Pattern(
                    "address_hi",
                    r"(?:मकान\s*नं\.?|मकान\s*नंबर|गली\s*नं\.?|मोहल्ला)\s*[:#-]?\s*[\w\u0900-\u097F/-]{1,20}",
                    0.85,
                ),
                Pattern("pincode", r"(?<!\d)[1-9]\d{5}(?!\d)", 0.75),
            ],
            supported_language="en",
        ),
    ]


@dataclass(frozen=True)
class RedactionResult:
    """Result of PII redaction on a single text."""

    redacted_text: str
    entity_counts: dict[str, int]


class PiiRedactor:
    """Offline Presidio-backed PII redactor with Indian & Devanagari coverage."""

    def __init__(self) -> None:
        self._analyzer = AnalyzerEngine(
            nlp_engine=_OfflineRegexNlpEngine(),
            supported_languages=["en"],
        )
        for rec in _build_indian_recognizers():
            self._analyzer.registry.add_recognizer(rec)
        self._anonymizer = AnonymizerEngine()  # type: ignore[no-untyped-call]

    def redact(self, text: str) -> RedactionResult:
        """Detect and replace PII in English, Hindi, or Hinglish text."""
        if not text:
            return RedactionResult(redacted_text="", entity_counts={})

        # Translate Devanagari digits 1-to-1 to ASCII so offsets match the original string.
        shadow = text.translate(_DEVANAGARI_DIGITS)
        results: list[RecognizerResult] = self._analyzer.analyze(
            text=shadow,
            language="en",
            score_threshold=0.6,
        )
        if not results:
            return RedactionResult(redacted_text=normalize_text(text), entity_counts={})

        counts: dict[str, int] = {}
        operators: dict[str, OperatorConfig] = {}
        for r in results:
            counts[r.entity_type] = counts.get(r.entity_type, 0) + 1
            operators[r.entity_type] = OperatorConfig(
                "replace", {"new_value": f"<{r.entity_type}>"}
            )

        anonymized = self._anonymizer.anonymize(
            text=text,
            analyzer_results=results,  # type: ignore[arg-type]
            operators=operators,
        )
        return RedactionResult(redacted_text=normalize_text(anonymized.text), entity_counts=counts)
