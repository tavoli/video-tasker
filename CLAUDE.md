# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Video Tasker is a Python CLI tool for video processing: converting MOV/MKV to MP4 via FFmpeg, extracting text/transcriptions from videos using Google Vertex AI (Gemini), and creating GitHub issues from video recordings or transcripts.

## Commands

### Running the CLI

```bash
# Via the bash wrapper (recommended, loads .env automatically)
./vt extract data/video.mkv
./vt convert data/video.mov
./vt create-issue bug-video.mkv

# Via uv directly
uv run python -m src.cli <command> [args]

# Via installed entry point
video-tasker <command> [args]
```

### Testing

```bash
pytest                              # all tests
pytest tests/test_converter.py      # single test file
pytest --cov=src                    # with coverage
```

### Code Quality

```bash
black src tests                     # formatting (line-length=100)
ruff src tests                      # linting
mypy src                            # type checking
```

### Install

```bash
uv pip install -e .                 # runtime deps
uv pip install -e ".[dev]"          # + dev deps
```

## Architecture

```
src/
├── cli.py                  # Click-based CLI, all commands defined here
├── converter/
│   ├── video_converter.py  # VideoConverter class (ffmpeg-python, tqdm progress)
│   ├── formats.py          # Codec presets (high/balanced/web/mobile)
│   └── validators.py       # Input/output validation, FFmpeg checks
├── extractor/
│   └── video_extractor.py  # VideoTextExtractor class (Vertex AI via google-genai)
└── utils/
    ├── logger.py           # Configurable logging with file rotation
    └── file_handler.py     # Static file/directory utilities
```

- **`cli.py`** is the main entry point and the largest file. All Click commands live here: `convert`, `batch`, `extract`, `extract-course`, `create-issue`, etc.
- **`vt`** is a bash wrapper that loads `.env`, resolves paths, and delegates to `uv run python -m src.cli`. For `create-issue`, it passes `--project-dir` with the caller's working directory.
- **Extraction flow**: local video -> upload to GCS via `gsutil` -> send to Vertex AI -> save result -> cleanup GCS.
- **Issue creation flow**: extract text (if video) -> detect GitHub repo from git remote -> analyze with Claude API -> validate labels against repo -> create via `gh` CLI.
- **Config**: `config/settings.yaml` holds defaults for presets, Vertex AI settings, and extraction params. Environment variables (especially `VIDEO_TASKER_BUCKET`) override config via `.env`.

## Prompts

AI prompts are stored as text files in `prompts/` and loaded at runtime by `cli.py`:

- **`course_extractor.txt`** — Used by `extract-course` command. Instructs Vertex AI (Gemini) to produce structured markdown with full transcription, on-screen content capture, section headers per slide, and a key takeaways summary.
- **`issue_generator.txt`** — Used by `create-issue` command. Portuguese-language prompt that receives `{transcript}`, `{project_dir}`, and `{repo}` placeholders. Instructs the model to search the project for related files (via Grep/Glob) and output a JSON object with `title`, `body`, `labels`, `type`, and `affected_files`.
- **`issue_generator_quick.txt`** — Lighter variant of the issue generator (no file searching). Uses the same JSON output format but skips project file analysis, producing faster results with `affected_files` always empty.

The full prompt uses `--quick` flag to toggle between the two issue generator variants. All issue content is generated in Portuguese.

## External Dependencies

System tools required: `ffmpeg`, `gcloud`/`gsutil` (Google Cloud SDK), `gh` (GitHub CLI).

## Code Style

- Python 3.9+, type hints on all function signatures (`disallow_untyped_defs = true`)
- Line length: 100 (both black and ruff)
- Ruff rules: E, F, W, B, I, N, UP
