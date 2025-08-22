import aiofiles
import aiohttp
from dotenv import load_dotenv
from pydub import AudioSegment
import os
import base64
from urllib.parse import urlparse
from utils.cache import get_cached_content, set_cached_content
from services.s3_service import download_file

load_dotenv()

user_audio_urls_by_key = {} # initialise a global dictionary to store user audio URLs


async def transcribe_audio_from_url(url, language="en"):
    try:
        transcript_text = get_cached_content(url, "tmp/descriptions_cache")
        if transcript_text:
            return {
                "text": transcript_text.split("\n")[0],
                "language": transcript_text.split("\n")[1],
            }

        parsed_url = urlparse(url)
        is_s3_url = parsed_url.netloc.endswith("amazonaws.com") # check if the URL is an S3 URL

        if is_s3_url:
            bucket_name = parsed_url.netloc.split(".")[0]
            object_key = parsed_url.path.lstrip("/")
            file_extension = os.path.splitext(url)[1]
            audio_filename = os.path.join(
                "tmp/audio_cache",
                object_key.replace("/", "_").replace(".", "_") + file_extension,
            )
            download_file(bucket_name, object_key, audio_filename)
            async with aiofiles.open(audio_filename, "rb") as audio_file:
                if file_extension.lower() == ".wav":
                    audio = AudioSegment.from_wav(audio_filename)
                    mp3_filename = audio_filename.replace(".wav", ".mp3")
                    audio.export(mp3_filename, format="mp3")

                    # Use the newly created MP3 file
                    async with aiofiles.open(mp3_filename, "rb") as mp3_file:
                        audio_data = await mp3_file.read()
                else:
                    audio_data = await audio_file.read()
        else:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    audio_data = await response.read()
            audio_filename = "audio.mp3"

        openai_whisper_v1_url = "https://api.openai.com/v1/audio/transcriptions" # at the time of writing (June 2024) the openai python client does not support language, despite what the docs say
        headers = {
            "Authorization": f'Bearer {os.getenv("OPENAI_API_KEY")}',
        }
        data = aiohttp.FormData()
        data.add_field(
            "file",
            audio_data,
            filename=audio_filename,
            content_type="application/octet-stream",
        )
        data.add_field("model", "whisper-1")
        data.add_field("language", language)
        async with aiohttp.ClientSession() as session:
            async with session.post(
                openai_whisper_v1_url, headers=headers, data=data
            ) as resp:
                transcription_response = await resp.json()

        set_cached_content(
            url, transcription_response["text"] + "\n" + language, "tmp/descriptions_cache"
        )
        user_audio_urls_by_key[url] = {
            "text": transcription_response["text"],
            "language": language,
        }

        return {"text": transcription_response["text"], "language": language}
    except Exception as e:
        print(e)
        return {"text": str(e)} # TODO: use a recursive function (see services/image_processing_service.py), preferably across different APIs to guarantee a valid response as opposed to an error which may be misinterpreted as a valid response
