"""
=============================================================================
CERTIFICATION STATUS SEMANTICS (DataX-Ray 360 — Phase 1.6 Closure)
=============================================================================
Normalizes certification status labels while keeping Layer 1 (Physical/Math)
and Layer 2 (Semantic/Business) statuses strictly separated.
=============================================================================
"""

from __future__ import annotations

from typing import Dict

CERTIFICATION_STATUSES = (
    "FULLY_VERIFIED",
    "VERIFIED_WITH_LIMITATIONS",
    "STILL_INCORRECT",
    "NEEDS_HUMAN_CONFIRMATION",
    "NOT_TESTED",
    "STALE_PERSISTED_OUTPUT",
)

LAYER1_STATUSES = ("PASS", "FAIL", "NOT_TESTED")
LAYER2_STATUSES = ("PASS", "PARTIAL_WITH_LIMITATIONS", "FAIL", "NEEDS_HUMAN_CONFIRMATION", "NOT_TESTED")


def resolve_certification_status(
    *,
    layer1_status: str,
    layer2_status: str,
    requires_human_confirmation: bool = False,
    is_persisted_legacy: bool = False,
) -> Dict[str, str]:
    """
    Maps independent Layer 1 and Layer 2 audit outcomes onto normalized
    certification status values without ever conflating partial fixes
    with `FULLY_VERIFIED`.
    """
    l1 = str(layer1_status or "NOT_TESTED").upper()
    l2 = str(layer2_status or "NOT_TESTED").upper()

    if is_persisted_legacy:
        overall = "STALE_PERSISTED_OUTPUT"
    elif l1 == "NOT_TESTED" and l2 == "NOT_TESTED":
        overall = "NOT_TESTED"
    elif requires_human_confirmation or l2 == "NEEDS_HUMAN_CONFIRMATION":
        overall = "NEEDS_HUMAN_CONFIRMATION"
    elif l1 == "FAIL" or l2 == "FAIL":
        overall = "STILL_INCORRECT"
    elif l2 == "PARTIAL_WITH_LIMITATIONS":
        overall = "VERIFIED_WITH_LIMITATIONS"
    elif l1 == "PASS" and l2 == "PASS":
        overall = "FULLY_VERIFIED"
    else:
        overall = "NOT_TESTED"

    return {
        "layer1_status": l1,
        "layer2_status": l2,
        "certification_status": overall,
    }
