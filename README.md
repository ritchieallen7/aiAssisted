# AI Assisted Assessment Marking

## Description

Marks assessments using several LLMs (Language Models).

## Prerequisites

- Python 3.6 or higher (will likely bug out on 3.12 due to the new string rules)
- `ffmpeg` installed

### Installing `ffmpeg`

To install `ffmpeg`, you can follow the instructions [here](https://ffmpeg.org/download.html).

On Ubuntu, you can install it using:
```sh
sudo apt update
sudo apt install ffmpeg
```

On MacOS, you can install it using Homebrew:
```sh
brew install ffmpeg
```

## Installation

1. Clone the repository:
```sh
git clone TODO
cd TODO
```

2. Install the required Python packages:
```sh
pip install .
```

## Usage

```sh
python main.py <assessment_id1> <assessment_id2> ... --disciplines <discipline1> <discipline2> ...
```

## Configuration

Make sure to set the following environment variables in a `.env`:

- `MONGODB_CONNECTION_STRING`
- `OPENAI_API_KEY`
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`