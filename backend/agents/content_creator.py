"""Agent 3: writes an Instagram post that also works on X, and draws its image."""

import json
import logging
from pathlib import Path

from llm import generate_image, generate_structured
from revision import Revision, revision_data, revision_rules
from schemas.campaign import (
    CampaignBrief,
    CompetitorAnalysis,
    InstagramPost,
    MarketingStrategy,
)

logger = logging.getLogger(__name__)

PROMPT_FILE = Path(__file__).parent.parent / "prompts" / "content_creator.md"

IMAGE_SIZE = "1024x1280"  # Instagram's tall 4:5 shape.
IMAGE_QUALITY = "medium"  # The main cost setting: "low" is cheaper, "high" dearer.
# Always added by our code, in case the description forgets to say it.
IMAGE_RULES = (
    "Make it look like a natural, high-quality photo for an Instagram post. "
    "Do not include any text, letters, numbers, logos, brand names or watermarks."
)

X_LIMIT = 280
# X counts these characters as one, and all others (such as emojis) as two.
X_SINGLE_RANGES = [(0, 4351), (8192, 8205), (8208, 8223), (8242, 8247)]


def run_content_creator(
    brief: CampaignBrief,
    strategy: MarketingStrategy,
    analysis: CompetitorAnalysis,
    user_request: str = "",
    revision: Revision | None = None,
) -> InstagramPost:
    """Write one post with one AI call. Raises LLMError if it fails."""
    findings = analysis.findings
    post = generate_structured(
        instructions=PROMPT_FILE.read_text(encoding="utf-8") + revision_rules(revision),
        user_input=json.dumps(
            {
                # The budget is private, and posts must not mention competitors.
                "brief": brief.model_dump(exclude={"budget", "competitors"}),
                "strategy": strategy.model_dump(),
                "opportunities": [
                    item.point for item in findings.differentiation_opportunities
                ]
                if findings
                else [],
                "competitor_names": [item.name for item in findings.competitors]
                if findings
                else [],
                "user_request": user_request.strip(),
                **revision_data(revision),
            },
            indent=2,
            ensure_ascii=False,
        ),
        output_model=InstagramPost,
    )
    return _tidy(post)


def create_post_image(image_description: str) -> bytes:
    """Draw the image for a post. Returns a JPEG. Raises LLMError if it fails.

    Kept apart from the captions, so they are still shown if the image fails.
    """
    return generate_image(
        prompt=f"{image_description}\n\n{IMAGE_RULES}",
        size=IMAGE_SIZE,
        quality=IMAGE_QUALITY,
    )


def _tidy(post: InstagramPost) -> InstagramPost:
    """Return a copy with clean hashtags and no X version that is too long."""
    tidied = post.model_copy(deep=True)
    for caption in tidied.captions:
        caption.hashtags = [
            "#" + tag.lstrip("#").replace(" ", "") for tag in caption.hashtags
        ]
        # Cutting it could change its meaning, so leave it empty instead.
        if x_length(caption.x_post) > X_LIMIT:
            logger.warning("Removed an X version that was over %d characters", X_LIMIT)
            caption.x_post = ""
    return tidied


def x_length(text: str) -> int:
    """Count characters the way X does. Joined emojis may count slightly high."""
    return sum(
        1 if any(start <= ord(char) <= end for start, end in X_SINGLE_RANGES) else 2
        for char in text
    )
