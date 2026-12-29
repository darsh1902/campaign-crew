"""Agent 1: turns the campaign brief into a marketing strategy."""

import json
from pathlib import Path

from llm import generate_structured
from revision import Revision, revision_data, revision_rules
from schemas.campaign import CampaignBrief, MarketingStrategy

PROMPT_FILE = Path(__file__).parent.parent / "prompts" / "strategist.md"


def run_strategist(
    brief: CampaignBrief, revision: Revision | None = None
) -> MarketingStrategy:
    """Raises LLMError if the AI request fails."""
    return generate_structured(
        instructions=PROMPT_FILE.read_text(encoding="utf-8") + revision_rules(revision),
        # Competitor details are left out: the Competitor Researcher handles them.
        user_input=json.dumps(
            {**brief.model_dump(exclude={"competitors"}), **revision_data(revision)},
            indent=2,
            ensure_ascii=False,
        ),
        output_model=MarketingStrategy,
    )
