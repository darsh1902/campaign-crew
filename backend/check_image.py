"""Makes one real image and saves it as check_image.jpg. Costs one to two cents.

Run from the backend folder: python check_image.py "optional image description"
"""

import sys
import time
from pathlib import Path

from agents.content_creator import create_post_image
from llm import LLMError

OUTPUT_FILE = Path(__file__).parent / "check_image.jpg"

SAMPLE_DESCRIPTION = (
    "A Monday morning train commute, with a plain ceramic travel mug as the main "
    "subject, held in a commuter's hand beside a window. Soft early light, with a "
    "blurred train interior behind. A warm, lightly humorous mood, in muted blues "
    "with gentle coffee-coloured warmth."
)

if __name__ == "__main__":
    started = time.monotonic()
    try:
        image = create_post_image(" ".join(sys.argv[1:]) or SAMPLE_DESCRIPTION)
    except LLMError as error:
        sys.exit(f"Failed: {error}")

    OUTPUT_FILE.write_bytes(image)
    print(f"Saved {OUTPUT_FILE} in {time.monotonic() - started:.0f} seconds")
