"""GSTIN structural validation only. A valid checksum is never proof of registration."""
import re

GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][A-Z0-9]Z[A-Z0-9]$")
_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def normalize_gstin(value: str) -> str:
    return value.strip().upper()


def is_valid_gstin(value: str) -> bool:
    gstin = normalize_gstin(value)
    if not GSTIN_RE.fullmatch(gstin):
        return False
    total, factor = 0, 2
    for char in reversed(gstin[:-1]):
        code = _CHARS.index(char)
        product = code * factor
        total += (product // 36) + (product % 36)
        factor = 1 if factor == 2 else 2
    return gstin[-1] == _CHARS[(36 - (total % 36)) % 36]