from dotenv import load_dotenv
import json
from frameworks import (
    primary_reading_framework,
    primary_writing_framework,
    primary_listening_framework,
    primary_speaking_framework,
    secondary_reading_framework,
    secondary_writing_framework,
    secondary_listening_framework,
    secondary_speaking_framework
)
import random
import os
from openai import AsyncOpenAI

load_dotenv()

async_openai = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def transform_can_do_string_into_random_and_array(original_string):
    # see below - line by line commments are overly confusing due to the nature of the function
    """
    Transform a structured string into a randomised string with index and an array of dictionaries.

    Args:
        original_string (str): The input string containing 'can-do' statements grouped by grades.

    Returns:
        tuple: A tuple containing:
            - new_string (str): A new string with randomized 'can-do' statements each prefixed with an index.
            - array (list): A list of dictionaries, each containing 'text' (can-do statement) and 'grade'.
    """
    array = []
    current_grade = "A"
    for line in original_string.split("\n"):
        stripped_line = line.strip()
        if stripped_line.startswith("Grade"):
            current_grade = stripped_line.split(" ")[1].strip(":")
        if (not stripped_line.startswith("Grade")) and stripped_line:
            array.append({"text": stripped_line, "grade": current_grade})

    random.shuffle(array)
    new_string = ""
    for index, can_do in enumerate(array):
        can_do_text = can_do["text"]
        new_string += f"{index}: {can_do_text}\n"
    return new_string, array


async def assess_items(
    processed_items: list,
    discipline: str,
    assessment_id: str,
    include_grade: bool,
    include_summary: bool,
) -> dict:
    framework_object = {
        "reading": {
            "secondary": secondary_reading_framework,
            "primary": primary_reading_framework,
        },
        "writing": {
            "secondary": secondary_writing_framework,
            "primary": primary_writing_framework,
        },
        "listening": {
            "secondary": secondary_listening_framework,
            "primary": primary_listening_framework,
        },
        "speaking": {
            "secondary": secondary_speaking_framework,
            "primary": primary_speaking_framework,
        },
    } # get the appropriate framework and randomised string and array for the assessment

    level_object = {
        "EALBASELINE1": "secondary",
        "EALBASELINE2": "primary",
        "EALBASELINE3": "secondary",
        "EALBASELINE4": "primary",
    } # get the level of the assessment based on the assessment_id

    framework = framework_object[discipline][level_object[assessment_id.split("-")[0]]] # get the appropriate framework based on the discipline and level
    framework_as_randomised_string, framework_as_randomised_array = (
        transform_can_do_string_into_random_and_array(framework)
    ) # transform the framework into a randomised string and array as not to bias the LLM

    example_json_input = {
        "meta": {"itemID": "<string>"},
        "system_provided": {
            "instructionText": "<string>",
            "secondInstructionText": "<string>",
            "question": "<string>",
            "questionIcon": {"description": "<string>"},
            "questionAudio": {"text": "<string>", "language": "<string>"},
            "correctAnswer": "<string>",
            "incorrectOptions": "<string[]>",
            "correctIcon": {"description": "<string>"},
            "incorrectIcons": '{ "description": "<string>" }[]',
            "textExtract": "<string>",
            "questionAudioText": "<string>",
        },
        "user_provided": {
            "answerGiven": "<string>",
            "userAudioURL": {"text": "<string>", "language": "<string>"},
        },
    }

    if include_summary:
        example_json_output = {
            "assessed_items": [
                {
                    "item_id": "meta.itemID",
                    "result": '"correct" | "partially correct" | "incorrect" | "partially incorrect" | "skipped"',
                    "comments": 'if (result != "skipped"): justify your result; else: skip key value pair;',
                    "can_do_statements_evidenced": "<list of dicts in format: <{ index: <number>, confidence: 'float between 0 and 1 inclusive where 0.5 is 50% confidence that the can do statement is evidenced by this item' }>>",
                    "can_do_statements_actively_contradicted": "<list of dicts in format: <{ index: <number>, confidence: 'float between 0 and 1 inclusive where 0.5 is 50% confidence that the can do statement is actively contradicted by this item' }>>",
                }
            ],
            "summary": "<briefly summarise the users performance - do not refer to any can do statements that the user did not meet>",
        }
    else:
        example_json_output = {
            "assessed_items": [
                {
                    "item_id": "meta.itemID",
                    "result": '"correct" | "partially correct" | "incorrect" | "partially incorrect" | "skipped"',
                    "comments": 'if (result != "skipped"): justify your result; else: skip key value pair;',
                    "can_do_statements_evidenced": "<list of dicts in format: <{ index: <number>, confidence: 'float between 0 and 1 inclusive where 0.5 is 50% confidence that the can do statement is evidenced by this item' }>>",
                    "can_do_statements_actively_contradicted": "<list of dicts in format: <{ index: <number>, confidence: 'float between 0 and 1 inclusive where 0.5 is 50% confidence that the can do statement is actively contradicted by this item' }>>",
                }
            ]
        }
        
    system_message = f"""
    You are an EAL (English as an additional language) assessment expert bot assessing a user's digital {discipline.lower()} assessment.

    [INSTRUCTIONS START]

    1. Receive the user's assessment items as a list of elements in the dict format: {str(example_json_input)}.
    2. Review and mark the items.
    3. For each item, list the can do statements partially or wholly met or actively contradicted by the user that are evidenced by this specific item.
    4. Return the results in the JSON format: {str(example_json_output)}. Return nothing but this JSON.

    [INSTRUCTIONS END]

    [CAN DO STATEMENTS START]

    {framework_as_randomised_string}

    [CAN DO STATEMENTS END]

    [CONDITIONS START]

    1. Mark only the user_provided object.
    2. Ignore any issues in the system_provided object.
    3. Do not reference any can do statements when marking the items.
    4. Accept dates in any reasonable format.
    5. Accept names with unconventional spellings.
    6. If the answer is spoken, do not punish the user for normal speech behaviours such as repeating the question.
    7. Audio and visual elements are converted to transcriptions and descriptions after the user answers the question. They would only have had access to the raw audio and visual elements when answering the question.
    8. Not all the user's assessment items will contain all the keys outlined in the given dict format. They will have been removed if not applicable or empty.
    9. Not every item has to evidence a can do statement.
    10. Can do statement confidence will likely rarely be 1, as that would imply complete confidence that the item evidences the user's ability to meet the can do statement.
    11. If the item is skipped, no can do statement can be evidenced by it and no comments are required.

    [CONDITIONS END]
    """

    llm_response = await async_openai.chat.completions.create(
        model="gpt-4o-2024-05-13",
        temperature=0,
        messages=[
            {"role": "system", "content": system_message},
            {"role": "user", "content": str(processed_items)},
        ],
        response_format={"type": "json_object"},
        seed=149
    )

    llm_response_as_json = json.loads(llm_response.choices[0].message.content)

    # see below - line by line commments are overly confusing due to the nature of the loop
    """
    Get the can do statements evidenced and contradicted by the user's assessment items and replace the indexes with the actual can do statements for the Mongo schema.
    
    """
    can_do_statements_evidenced = []
    for index, assessed_item in enumerate(llm_response_as_json["assessed_items"], start=0):
        if "can_do_statements_evidenced" in assessed_item:
            for index_i, can_do_statement in enumerate(
                assessed_item["can_do_statements_evidenced"], start=0
            ):
                index_from_can_do_statement = can_do_statement["index"]
                can_do = framework_as_randomised_array[index_from_can_do_statement]
                del llm_response_as_json["assessed_items"][index][
                    "can_do_statements_evidenced"
                ][index_i]["index"]
                if (
                    float(can_do_statement["confidence"]) >= 0.7
                    and can_do not in can_do_statements_evidenced
                ):
                    can_do_statements_evidenced.append(
                        {
                            "grade": can_do["grade"],
                            "text": can_do["text"],
                            "index": index_from_can_do_statement,
                            "confidence": can_do_statement["confidence"],
                        }
                    )
                llm_response_as_json["assessed_items"][index][
                    "can_do_statements_evidenced"
                ][index_i]["text"] = can_do["text"]
                llm_response_as_json["assessed_items"][index][
                    "can_do_statements_evidenced"
                ][index_i]["grade"] = can_do["grade"]

    can_do_statements_actively_contradicted = []
    for index, assessed_item in enumerate(llm_response_as_json["assessed_items"], start=0):
        if "can_do_statements_actively_contradicted" in assessed_item:
            for index_i, can_do_statement in enumerate(
                assessed_item["can_do_statements_actively_contradicted"], start=0
            ):
                index_from_can_do_statement = can_do_statement["index"]
                can_do = framework_as_randomised_array[index_from_can_do_statement]
                del llm_response_as_json["assessed_items"][index][
                    "can_do_statements_actively_contradicted"
                ][index_i]["index"]
                if (
                    float(can_do_statement["confidence"]) >= 0.7
                    and can_do not in can_do_statements_actively_contradicted
                ):
                    can_do_statements_actively_contradicted.append(
                        {
                            "grade": can_do["grade"],
                            "text": can_do["text"],
                            "index": index_from_can_do_statement,
                            "confidence": can_do_statement["confidence"],
                        }
                    )
                llm_response_as_json["assessed_items"][index][
                    "can_do_statements_actively_contradicted"
                ][index_i]["text"] = can_do["text"]
                llm_response_as_json["assessed_items"][index][
                    "can_do_statements_actively_contradicted"
                ][index_i]["grade"] = can_do["grade"]

    if include_grade:
        if len(can_do_statements_evidenced) <= 2:
            llm_response_as_json["grade"] = "A" # if the user has only met 2 or less can do statements, they are given an A grade
        else:
            grading_system_message = "You are a final grade calculator. Return only a single capital letter either A, B, C, D, or E where A is the lowest score and E is the highest."

            grading_llm_response = await async_openai.chat.completions.create(
                model="ft:gpt-3.5-turbo-0125:flashacademy:grading-16-04-2024:9Ee0gpzT",
                seed=1421497709,
                temperature=0,
                messages=[
                    {
                        "role": "system",
                        "content": grading_system_message,
                    },
                    {
                        "role": "user",
                        "content": str(
                            [
                                can_do_statement["grade"]
                                for can_do_statement in can_do_statements_evidenced
                            ]
                        ),
                    },
                ],
            )

            llm_response_as_json["grade"] = grading_llm_response.choices[0].message.content

    return llm_response_as_json, llm_response.usage.prompt_tokens, llm_response.usage.completion_tokens
