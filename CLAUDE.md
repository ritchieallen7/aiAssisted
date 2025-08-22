# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an AI-assisted assessment marking system that evaluates student assessments using OpenAI's language models. It processes audio transcriptions, image descriptions, and text responses across four disciplines: reading, writing, listening, and speaking.

## Key Commands

### Installation
```bash
pip install -r requirements.txt
```

### Running the Application
```bash
python main.py <assessment_id1> <assessment_id2> ... --disciplines <discipline1> <discipline2> ...
```

Example:
```bash
python main.py EALBASELINE1-001 --disciplines reading writing
```

### Environment Setup
Create a `.env` file with:
- `MONGODB_CONNECTION_STRING`
- `OPENAI_API_KEY`
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`

## Architecture

### Core Processing Flow
1. **Data Retrieval**: Fetches assessment data from MongoDB (`database/mongo_helpers.py`)
2. **Media Processing**: 
   - Audio transcription via OpenAI Whisper (`services/transcription_service.py`)
   - Image description via OpenAI Vision (`services/image_processing_service.py`)
3. **Assessment**: Evaluates items using OpenAI GPT models with discipline-specific frameworks (`services/openai_service.py`)
4. **Frameworks**: Contains grading rubrics for primary/secondary levels across all disciplines (`frameworks.py`)

### Key Models
- `Assessment`: Combines user responses with system items (models/assessment.py:1-53)
- `UserItem`: Represents individual user responses (models/user_item.py)

### Service Layer
- **OpenAI Service**: Core assessment logic with randomized framework application to avoid bias (services/openai_service.py:51-200)
- **S3 Service**: Handles AWS S3 operations for media files (services/s3_service.py)
- **Transcription Service**: Audio-to-text conversion (services/transcription_service.py)
- **Image Processing**: Visual content analysis (services/image_processing_service.py)

### Important Design Decisions
- Frameworks are randomized before LLM processing to prevent positional bias
- Async/await pattern used throughout for concurrent media processing
- Temporary files are cached locally then cleared after processing
- Assessment IDs follow pattern: `{LEVEL}-{NUMBER}` where LEVEL determines primary/secondary framework selection

## Python Version Note
Requires Python 3.6+ but may have issues with Python 3.12+ due to string handling changes (as noted in README).

## Testing
No test framework currently configured. Consider implementing tests for the assessment logic and service integrations.