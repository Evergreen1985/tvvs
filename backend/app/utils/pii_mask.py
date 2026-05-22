"""
PII masking utilities.

Applied to:
 - Feedback JSONL export (plates, names, emails)
 - Audit log API responses (actor, details fields)
 - Any other external-facing export

Masking strategy:
  plate    AA·····ZZ  (first 2 + last 2 chars visible, rest replaced with ·)
  email    a·····@domain.tld
  name     A. Surname  (first initial + full surname)
  generic  first 2 + last 2 chars visible
"""

import re
from typing import Any


def mask_plate(plate: str) -> str:
    """AA·····ZZ — keep first 2 and last 2 characters."""
    if not plate or len(plate) <= 4:
        return "·" * max(len(plate), 4)
    return plate[:2] + "·" * (len(plate) - 4) + plate[-2:]


def mask_email(email: str) -> str:
    """a·····@domain.tld — mask local part except first character."""
    if not email or "@" not in email:
        return "·····@·····"
    local, domain = email.split("@", 1)
    masked_local = local[0] + "·" * max(len(local) - 1, 4)
    return f"{masked_local}@{domain}"


def mask_name(name: str) -> str:
    """A. Surname — first initial + full surname."""
    if not name:
        return "·····"
    parts = name.strip().split()
    if len(parts) == 1:
        return parts[0][0] + "·" * (len(parts[0]) - 1) if len(parts[0]) > 1 else parts[0]
    return f"{parts[0][0]}. {' '.join(parts[1:])}"


def mask_generic(value: str, visible: int = 2) -> str:
    """Show first N and last N characters, mask the rest."""
    if not value or len(value) <= visible * 2:
        return "·" * max(len(value), 4)
    return value[:visible] + "·" * (len(value) - visible * 2) + value[-visible:]


# Field name heuristics for auto-detection
_PLATE_KEYS = re.compile(r"plate|reg_no|registration|licence|license", re.I)
_EMAIL_KEYS = re.compile(r"email|e_mail|mail", re.I)
_NAME_KEYS  = re.compile(r"(owner|person|driver|holder|applicant).*name|full_name|contact_name", re.I)


def mask_record(record: dict[str, Any], *, strict: bool = False) -> dict[str, Any]:
    """
    Return a copy of *record* with PII fields masked.

    strict=True: also mask fields whose values look like plates / emails
                 even when the key name is not a known PII key.
    """
    out = {}
    for k, v in record.items():
        if v is None:
            out[k] = v
            continue
        sv = str(v)
        if _PLATE_KEYS.search(k):
            out[k] = mask_plate(sv)
        elif _EMAIL_KEYS.search(k):
            out[k] = mask_email(sv)
        elif _NAME_KEYS.search(k):
            out[k] = mask_name(sv)
        elif strict and _looks_like_plate(sv):
            out[k] = mask_plate(sv)
        elif strict and _looks_like_email(sv):
            out[k] = mask_email(sv)
        else:
            out[k] = v
    return out


def _looks_like_plate(value: str) -> bool:
    return bool(re.match(r"^[A-Z0-9]{5,10}$", value.strip().upper()))


def _looks_like_email(value: str) -> bool:
    return bool(re.match(r"^[^@]+@[^@]+\.[a-z]{2,}$", value.strip(), re.I))
