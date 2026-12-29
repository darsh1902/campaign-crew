"""Helps an agent improve its earlier work after feedback from the analyst."""

from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel

from schemas.campaign import RevisionRecord

REVISION_RULES = """
# This is a revision

You have done this task before. The input also contains `revision`:

- **previous_version**: your earlier work.
- **requests**: what the marketing analyst wants changed, and why. If this is empty, another agent's work has changed, so update yours to match it.

Return a complete new version. Fix what the requests ask for, and keep the parts that already work. Every rule above still applies: if a request would need a fact you were not given, or would break a rule, solve the problem another way.
"""


@dataclass
class Revision:
    previous: BaseModel
    requests: list[RevisionRecord]


def revision_rules(revision: Revision | None) -> str:
    """Extra instructions for the prompt. Empty on a first run."""
    return REVISION_RULES if revision else ""


def revision_data(revision: Revision | None) -> dict[str, Any]:
    """Extra input for the AI. Empty on a first run."""
    if not revision:
        return {}
    return {
        "revision": {
            "previous_version": revision.previous.model_dump(),
            "requests": [
                request.model_dump(include={"reason", "instruction"})
                for request in revision.requests
            ],
        }
    }
