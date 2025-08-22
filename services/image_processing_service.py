import os
import base64
import httpx
import re
from urllib.parse import urlparse
from utils.cache import get_cached_content, set_cached_content
from services.openai_service import async_openai


async def describe_image_from_url(url, question="", answer=""):
    try:
        description = get_cached_content(url, "tmp/descriptions_cache")
        if description:
            return {"description": description}

        if "LETTER" in url:
            letter = extract_letter(url)
            set_cached_content(url, letter, "tmp/descriptions_cache")
            return {"description": letter}

        match = re.search(r"([^/]+)\.[^\.]+$", url) # extracts the metadata (BAG.PNG, etc.) from the url
        url_metadata = match.group(1) if match else ""
        description, prompt_tokens, completion_tokens = await process_image(
            url, url_metadata, question, answer
        )

        set_cached_content(url, description, "tmp/descriptions_cache")

        return {
            "description": description,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
        }
    except Exception as e:
        print(e)
        return {"description": str(e)}


def extract_letter(url: str) -> str: # pulls the letter from the url, removing the need for a vision model
    try:
        pattern = r"LETTER_([A-Z_]+)\.png"
        match = re.search(pattern, url)
        if match:
            letter = match.group(1)
            return (
                letter.replace("CAP_", "")
                if letter.startswith("CAP_")
                else letter.lower()
            )
        return "Error"
    except Exception as e:
        print(e)
        return str(e)


def sanitize_string(s): # removes special characters from the string
    return (
        s.replace("/", "")
        .replace("?", "")
        .replace("&", "")
        .replace(":", "")
        .replace(".", "")
    )


async def process_image(
    url, url_metadata, question, answer, recursion_count=0, max_recursion=10 # recursion_count and max_recursion are used to limit the number of retries, basically unused since the api has become more stable
):
    try:
        answer_text = answer.get("text", "") if isinstance(answer, dict) else answer # extracts the answer text from the answer object, required for some string/special character/json parsing issues
        store = f"tmp/descriptions_cache/{sanitize_string(url_metadata[:16])}_{sanitize_string(question[:32])}_{sanitize_string(answer_text[:32])}" # TODO: update unique store path for each image to hashing, kept as so for readability
        if os.path.exists(store):
            with open(store, "r") as f:
                return f.read(), 0, 0

        llm_response = await async_openai.chat.completions.create(
            model="gpt-4o-2024-05-13",
            seed=149,
            messages=[
                {
                    "role": "system",
                    "content": f"""
                    You are an image description bot describing images in the context of question for an EAL learning platform.

                    [INSTRUCTIONS START]

                    1. Receive an image.
                    2. Describe the image referencing the additional context.
                    3. Return the description.

                    [INSTRUCTIONS END]

                    [ADDITIONAL CONTEXT START]

                    1. The url contains this text: {url_metadata}.
                    2. The question is: {question}.
                    3. The user has answered: {answer}.

                    [ADDITIONAL CONTEXT END]
                    """, # additional context is provided to the model to help it generate a more accurate description and focus on the relevant details in the image
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": url,
                                "detail": "high" # determined from (here)[https://platform.openai.com/docs/guides/vision]
                            },
                        },
                    ],
                },
            ],
        )

        store = f"tmp/descriptions_cache/{sanitize_string(url_metadata[:16])}_{sanitize_string(question[:32])}_{sanitize_string(answer_text[:32])}"# TODO: update unique store path for each image to hashing, kept as so for readability
        with open(store, "w") as f:
            f.write(llm_response.choices[0].message.content) # update store

        return llm_response.choices[0].message.content, llm_response.usage.prompt_tokens, llm_response.usage.completion_tokens
    except Exception as e:
        print(e)
        if recursion_count <= max_recursion:
            return await process_image(
                url, url_metadata, question, answer, recursion_count + 1, max_recursion
            ) # TODO: spread failures across multiple APIs to guarantee a valid response
