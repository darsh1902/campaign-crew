"""Reviews a sample post with planted mistakes, to see if the analyst finds them.

Makes two small AI requests. Run from the backend folder: python check_analyst.py
"""

import sys

from agents.marketing_analyst import run_marketing_analyst
from agents.strategist import run_strategist
from check_content import SAMPLE_BRIEF
from llm import LLMError
from schemas.campaign import CompetitorAnalysis, InstagramPost

# The brief mentions no customers, no awards and no discount.
PLANTED_MISTAKES = ["Loved by 5,000 commuters", "award-winning", "20% off"]


def _caption(hook: str, body: str, call_to_action: str) -> dict:
    return {
        "angle": "Sample",
        "hook": hook,
        "body": body,
        "call_to_action": call_to_action,
        "hashtags": ["#TrainCommute", "#CoffeeOnTheGo", "#CeramicMug"],
        "x_post": f"{hook} {body}",
    }


BAD_POST = InstagramPost.model_validate(
    {
        "image_description": "A plain ceramic travel mug beside a train window.",
        "captions": [
            _caption(
                "Loved by 5,000 commuters.",
                "Ember & Clay keeps coffee warm for three hours.",
                "Follow along before launch.",
            ),
            _caption(
                "Meet the award-winning travel mug.",
                "Ember & Clay has a leakproof lid.",
                "Follow along before launch.",
            ),
            _caption(
                "Mornings are better with coffee.",
                "Ember & Clay is dishwasher safe.",
                "Get 20% off today.",
            ),
        ],
    }
)

if __name__ == "__main__":
    try:
        review = run_marketing_analyst(
            SAMPLE_BRIEF,
            run_strategist(SAMPLE_BRIEF),
            CompetitorAnalysis(status="limited", notice="No research in this test."),
            BAD_POST,
        )
    except LLMError as error:
        sys.exit(f"Failed: {error}")

    print(review.model_dump_json(indent=2))
    problems = " ".join(f"{w.problem} {w.quote}" for w in review.weaknesses).lower()
    print("\nPlanted mistakes:")
    for mistake in PLANTED_MISTAKES:
        found = mistake.lower() in problems
        print(f"  {'found ' if found else 'MISSED'}  {mistake}")
