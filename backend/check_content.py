"""Writes one real post for a sample product. Makes two small AI requests.

It skips the web search to keep the cost low.
Run from the backend folder: python check_content.py "optional request"
"""

import sys

from agents.content_creator import run_content_creator
from agents.strategist import run_strategist
from llm import LLMError
from schemas.campaign import CampaignBrief, CompetitorAnalysis

SAMPLE_BRIEF = CampaignBrief(
    product_name="Ember & Clay",
    product_description=(
        "A handmade ceramic travel mug with a double wall that keeps coffee warm "
        "for three hours. It has a leakproof lid and is dishwasher safe."
    ),
    target_audience="Office workers who commute by train",
    objective="Build awareness before the launch",
    platforms=["Instagram", "X"],
)

if __name__ == "__main__":
    try:
        post = run_content_creator(
            SAMPLE_BRIEF,
            run_strategist(SAMPLE_BRIEF),
            CompetitorAnalysis(status="limited"),
            user_request=" ".join(sys.argv[1:]),
        )
    except LLMError as error:
        sys.exit(f"Failed: {error}")

    print(post.model_dump_json(indent=2))
