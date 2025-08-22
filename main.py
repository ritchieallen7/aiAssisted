import argparse
import asyncio
from database.mongo_helpers import (
    get_user_assessment_by_id,
    get_user_items_by_assessment_id_and_discipline,
    get_items_by_ids,
)
from services.openai_service import assess_items
from services.transcription_service import transcribe_audio_from_url
from services.image_processing_service import describe_image_from_url
import time
from utils.cache import clear_directory
from utils.helpers import create_directories
from models.assessment import Assessment
from models.user_item import UserItem


# TODO: key name casing varies between the UserItem and Item models, consider standardising

async def main(assessment_id, discipline, include_grade, include_summary):

    prompt_tokens = 0
    completion_tokens = 0
    start_time = time.time()

    user_assessment = get_user_assessment_by_id(
        assessment_id, {"_id": 0, "disciplineGrades": 1}
    )
    user_items_data = get_user_items_by_assessment_id_and_discipline(
        assessment_id,
        discipline,
        {
            "itemID": 1,
            "answerGiven": 1,
            "userAudioURL": 1,
            "marked": 1,
            "correct": 1,
            "_id": 0,
        },
    )

    user_item_key_transformations = {
        "itemID": "id",
        "answerGiven": "answer_given",
        "userAudioURL": "user_audio_url",
    } # transform the key names to match the UserItem model
    user_items = [
        UserItem(
            **{user_item_key_transformations.get(k, k): v for k, v in item.items()}
        )
        for item in user_items_data
    ]

    item_ids = [item.id for item in user_items]
    items = get_items_by_ids(
        item_ids,
        {
            "questions": {"$slice": 1},
            "discipline": 0,
            "assessmentID": 0,
            "assessmentGrade": 0,
            "difficulty": 0,
            "isActive": 0,
            "_id": 0,
        },
    )

    assessment = Assessment(
        assessment_id, discipline, user_assessment, user_items, items
    )
    assessment.combine_and_format_items()
    assessment.remove_empty_keys_and_indexes()

    # see below - line by line commments are overly confusing due to the nature of the loop
    """
    Asynchronously transcribe audio files nested within the assessment items.
    
    """
    tasks = [] # TODO: consider audio specific naming
    audio_extensions = [".mp3", ".wav", ".ogg"]
    for item in assessment.combined_items:
        for key, value in item.items():
            for nested_key, nested_value in value.items():
                if isinstance(nested_value, str) and any(
                    nested_value.endswith(ext) for ext in audio_extensions
                ):
                    # TODO: Implement more lenient pronunciation/single word/phrase checking
                    # 1: Check if the question asks for a specific single word or sentence using GPT 3.5
                    # 2: If so, call the open source Whisper endpoint with the adjustment found (here)[https://github.com/openai/whisper/discussions/478]
                    #    and return a list of possible transcriptions with a key explaining the situation.
                    #    Update the system message to explicitly handle this case.
                    # 3: Else, continue as shown below
                    task = asyncio.create_task(
                        transcribe_audio_from_url(nested_value, "en")
                    )
                    tasks.append((task, item, key, nested_key, None))
                elif isinstance(nested_value, list):
                    for index, array_item in enumerate(nested_value):
                        if any(array_item.endswith(ext) for ext in audio_extensions):
                            task = asyncio.create_task(
                                transcribe_audio_from_url(array_item, "en")
                            )
                            tasks.append((task, item, key, nested_key, index))
    results = await asyncio.gather(*[task[0] for task in tasks])
    for result, task_info in zip(results, tasks):
        _, item, key, identifier, index = task_info
        if index is not None:
            item[key][identifier][index] = result
        else:
            item[key][identifier] = result

    # see below - line by line commments are overly confusing due to the nature of the loop
    """
    Asynchronously describe image files nested within the assessment items.
    
    """
    tasks = [] # TODO: consider image specific naming
    image_extensions = [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff"]
    for item in assessment.combined_items:
        for key, value in item.items():
            for nested_key, nested_value in value.items():
                if isinstance(nested_value, str) and any(
                    nested_value.endswith(ext) for ext in image_extensions
                ):
                    question = item["system_provided"].get(
                        "instructionText",
                        item["system_provided"].get(
                            "question",
                            item["system_provided"]
                            .get("questionAudio", {})
                            .get("text", ""),
                        ),
                    )
                    answer = (
                        item["user_provided"]["answer_given"]
                        if "answer_given" in item["user_provided"]
                        else ""
                    )
                    task = asyncio.create_task(
                        describe_image_from_url(nested_value, question, answer)
                    )
                    tasks.append((task, item, key, nested_key, None))
                elif isinstance(nested_value, list):
                    for index, array_item in enumerate(nested_value):
                        if any(array_item.endswith(ext) for ext in image_extensions):
                            question = item["system_provided"].get(
                                "instructionText",
                                item["system_provided"].get(
                                    "question",
                                    item["system_provided"]
                                    .get("questionAudio", {})
                                    .get("text", ""),
                                ),
                            )
                            answer = (
                                item["user_provided"]["answer_given"]
                                if "answer_given" in item["user_provided"]
                                else ""
                            )
                            task = asyncio.create_task(
                                describe_image_from_url(array_item, question, answer)
                            )
                            tasks.append((task, item, key, nested_key, index))
    results = await asyncio.gather(*[task[0] for task in tasks])
    for result, task_info in zip(results, tasks):
        _, item, key, identifier, index = task_info
        if "prompt_tokens" in result:
            prompt_tokens += result["prompt_tokens"]
        if "completion_tokens" in result:
            completion_tokens += result["completion_tokens"]
        if index is not None:
            item[key][identifier][index] = result["description"]
        else:
            item[key][identifier] = result

    clear_directory("tmp")

    (
        assessment_result,
        assessment_result_prompt_tokens,
        assessment_result_completion_tokens,
    ) = await assess_items(
        assessment.combined_items,
        discipline,
        assessment_id,
        include_grade,
        include_summary,
    )

    end_time = time.time()

    print(f"Assessment completed for {assessment_id} - {discipline}")
    print(assessment_result)

    time_taken = round(end_time - start_time, 2)
    print(f"Time taken: {time_taken} seconds")

    prompt_cost = (assessment_result_prompt_tokens / 1000) * 0.005 # check (here)[https://openai.com/api/pricing/]
    completion_cost = (assessment_result_completion_tokens / 1000) * 0.015 # check (here)[https://openai.com/api/pricing/]

    print(f"Prompt tokens: {assessment_result_prompt_tokens} ({prompt_cost:.2f} USD)")
    print(f"Completion tokens: {assessment_result_completion_tokens} ({completion_cost:.2f} USD)")


async def run_all(assessment_ids, disciplines):
    tasks = [
        main(assessment_id, discipline, True, True)
        for assessment_id in assessment_ids
        for discipline in disciplines
    ]
    await asyncio.gather(*tasks)


def main_entry():
    create_directories()

    # Parse command-line arguments
    parser = argparse.ArgumentParser(description="Run assessments.")
    parser.add_argument(
        "assessment_ids", nargs="+", help="List of assessment IDs to process"
    )
    parser.add_argument(
        "--disciplines",
        nargs="+",
        default=["reading", "writing", "listening", "speaking"],
        help="List of disciplines to process",
    )

    args = parser.parse_args()

    # Run assessments with provided arguments
    asyncio.run(run_all(args.assessment_ids, args.disciplines))


if __name__ == "__main__":
    main_entry()
