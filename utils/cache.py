import os
import hashlib
import shutil


def get_cache_filename(url, cache_dir):
    filename = hashlib.md5(url.encode()).hexdigest()
    return os.path.join(cache_dir, filename)


def get_cached_content(url, cache_dir):
    filename = get_cache_filename(url, cache_dir)
    if os.path.exists(filename):
        with open(filename, "r") as f:
            return f.read()
    return None


def set_cached_content(url, content, cache_dir):
    filename = get_cache_filename(url, cache_dir)
    with open(filename, "w") as f:
        f.write(content)


def clear_directory(directory):
    try:
        for filename in os.listdir(directory):
            file_path = os.path.join(directory, filename)
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.unlink(file_path)
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path)
    except Exception as e:
        print(e)
