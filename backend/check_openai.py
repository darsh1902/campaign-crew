"""Sends one tiny real request to check the key, the model and structured output.

Run from the backend folder: python check_openai.py
"""

import sys

from pydantic import BaseModel

from llm import LLMError, generate_structured, get_model


class Tagline(BaseModel):
    product: str
    tagline: str
    word_count: int


if __name__ == "__main__":
    try:
        result = generate_structured(
            instructions="Write one short tagline for the product.",
            user_input="A ceramic mug that keeps coffee warm.",
            output_model=Tagline,
        )
    except LLMError as error:
        sys.exit(f"Failed: {error}")

    print(f"Success! {get_model()} replied in the right format:")
    print(result.model_dump_json(indent=2))
