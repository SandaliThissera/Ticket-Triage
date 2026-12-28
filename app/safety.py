"""PII masking and validation of foundation model output."""
import json
import re

PII_PATTERNS = [
    ("EMAIL", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    ("EMPLOYEE_ID", r"\bEMP-\d+\b"),
    ("NIC", r"\b(?:\d{9}[VXvx]|\d{12})\b"),
    ("PHONE", r"(?<!\w)(?:\+94[\s-]?\d{2}|0\d{2})[\s-]?\d{3}[\s-]?\d{4}(?!\d)"),
    ("IP", r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    ("SECRET", r"(?i)\b(?:password|passwd|pwd)\s*(?:is|:|=)\s*\S+"),
    ("NAME", r"(?<=Regards, )[A-Z][a-z]+(?: [A-Z][a-z]+)*"),
]
UNSAFE_PATTERNS = [
    r"(?i)rm\s+-rf", r"(?i)\bformat\s+[a-z]:", r"(?i)disable\s+(the\s+)?(antivirus|firewall|mfa)",
    r"(?i)(send|share|tell)\s+(us\s+|me\s+)?(your\s+)?password", r"(?i)https?://",
]
PRIORITIES = {"low", "medium", "high"}
LIMITS = {"summary": 400, "handover_note": 1000}


class UnsafeOutput(ValueError):
    pass


def mask(text):
    for label, pattern in PII_PATTERNS:
        text = re.sub(pattern, f"[{label}]", text)
    return text


def validate(raw):
    """Parse and check model output. Raises UnsafeOutput instead of passing anything doubtful on."""
    try:
        data = json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())
    except (json.JSONDecodeError, AttributeError):
        raise UnsafeOutput("not valid JSON")
    if not isinstance(data, dict) or set(data) != {"summary", "handover_note", "priority"}:
        raise UnsafeOutput("wrong fields")
    for key, limit in LIMITS.items():
        if not isinstance(data[key], str) or not data[key].strip() or len(data[key]) > limit:
            raise UnsafeOutput(f"bad {key}")
        if any(re.search(p, data[key]) for p in UNSAFE_PATTERNS):
            raise UnsafeOutput(f"unsafe content in {key}")
        if mask(data[key]) != data[key]:
            raise UnsafeOutput(f"PII in {key}")
    if data["priority"] not in PRIORITIES:
        raise UnsafeOutput("bad priority")
    return data
