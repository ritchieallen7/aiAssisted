import os


def create_directories():
    directories = [
        "tmp",
        "tmp/transcriptions_cache", # cache for transcriptions
        "tmp/audio_cache", # temporary storage for downloaded audio files
        "tmp/descriptions_cache", # cache for image descriptions
    ]
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
