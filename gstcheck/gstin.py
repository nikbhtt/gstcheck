"""GSTIN structure and check-digit validation.

A GSTIN has 15 characters:
  2 digits   state code
  10 chars   PAN of the business (AAAAA9999A)
  1 char     entity number for that PAN in the state (1-9, A-Z)
  1 char     'Z' by default
  1 char     check digit (base-36 Luhn-style checksum over the first 14)
"""

from __future__ import annotations

import re

CHARSET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# State and UT codes used in GSTINs and place of supply.
STATE_CODES = {
    "01": "Jammu and Kashmir", "02": "Himachal Pradesh", "03": "Punjab",
    "04": "Chandigarh", "05": "Uttarakhand", "06": "Haryana", "07": "Delhi",
    "08": "Rajasthan", "09": "Uttar Pradesh", "10": "Bihar", "11": "Sikkim",
    "12": "Arunachal Pradesh", "13": "Nagaland", "14": "Manipur", "15": "Mizoram",
    "16": "Tripura", "17": "Meghalaya", "18": "Assam", "19": "West Bengal",
    "20": "Jharkhand", "21": "Odisha", "22": "Chhattisgarh", "23": "Madhya Pradesh",
    "24": "Gujarat", "26": "Dadra and Nagar Haveli and Daman and Diu",
    "27": "Maharashtra", "29": "Karnataka", "30": "Goa", "31": "Lakshadweep",
    "32": "Kerala", "33": "Tamil Nadu", "34": "Puducherry",
    "35": "Andaman and Nicobar Islands", "36": "Telangana", "37": "Andhra Pradesh",
    "38": "Ladakh", "97": "Other Territory", "99": "Centre Jurisdiction",
}

_SHAPE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


def gstin_checksum(first14: str) -> str:
    """Return the check character for the first 14 characters of a GSTIN."""
    if len(first14) != 14:
        raise ValueError("need exactly 14 characters")
    total = 0
    for i, ch in enumerate(first14.upper()):
        if ch not in CHARSET:
            raise ValueError(f"invalid character {ch!r}")
        product = CHARSET.index(ch) * (2 if i % 2 else 1)
        total += product // 36 + product % 36
    return CHARSET[(36 - total % 36) % 36]


def validate_gstin(value: str | None) -> list[str]:
    """Return a list of problems with a GSTIN (empty list means valid)."""
    if value is None or not str(value).strip():
        return ["missing"]
    g = str(value).strip().upper()
    if len(g) != 15:
        return [f"length {len(g)}, expected 15"]
    if not _SHAPE.match(g):
        return ["format does not match 99AAAAA9999A9Z9"]
    problems = []
    if g[:2] not in STATE_CODES:
        problems.append(f"unknown state code {g[:2]}")
    if gstin_checksum(g[:14]) != g[14]:
        problems.append("check digit mismatch")
    return problems


def state_of(gstin: str) -> str:
    return str(gstin).strip()[:2]
