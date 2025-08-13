# Video Tasker

A Python tool for converting MOV and MKV video files to MP4 format and extracting text/transcriptions using Google's Vertex AI.

## Features

- **Video Conversion**: Convert MOV and MKV files to MP4 format
- **Text Extraction**: Extract speech and descriptions from videos using Vertex AI
- **Batch Processing**: Convert and extract from multiple videos at once
- **Quality Presets**: Choose from high, balanced, web, or mobile quality settings
- **Progress Tracking**: Real-time progress bars during conversion
- **CLI Interface**: Easy-to-use command-line interface with multiple commands
- **Logging**: Comprehensive logging for debugging and monitoring

## Prerequisites

- Python 3.9 or higher
- FFmpeg installed on your system
- Google Cloud SDK with gsutil (for text extraction)
- uv package manager (recommended)
- Google Cloud project with Vertex AI API enabled (for text extraction)

### Installing FFmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install ffmpeg
```

**Windows:**
Download from [FFmpeg official website](https://ffmpeg.org/download.html)

### Installing Google Cloud SDK

**macOS:**
```bash
brew install google-cloud-sdk
```

**Ubuntu/Debian:**
```bash
echo "deb [signed-by=/usr/share/keyrings/cloud.google.gpg] https://packages.cloud.google.com/apt cloud-sdk main" | sudo tee -a /etc/apt/sources.list.d/google-cloud-sdk.list
curl https://packages.cloud.google.com/apt/doc/apt-key.gpg | sudo apt-key --keyring /usr/share/keyrings/cloud.google.gpg add -
sudo apt-get update && sudo apt-get install google-cloud-sdk
```

**Windows:**
Download from [Google Cloud SDK website](https://cloud.google.com/sdk/docs/install)

**Authenticate with Google Cloud:**
```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
```

## Installation

### Using uv (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd video-tasker

# Install with uv
uv pip install -e .

# Or install with development dependencies
uv pip install -e ".[dev]"
```

### Using pip

```bash
# Clone the repository
git clone <repository-url>
cd video-tasker

# Install
pip install -e .

# Or install with development dependencies
pip install -e ".[dev]"
```

## Usage

### Video Conversion Commands

**Convert a single file:**
```bash
video-tasker convert path/to/video.mov
```

**Convert with specific preset:**
```bash
video-tasker convert video.mov --preset high
```

**Batch convert all videos in data directory:**
```bash
video-tasker batch
```

**List available videos:**
```bash
video-tasker list --detailed
```

**Show available presets:**
```bash
video-tasker presets
```

### Text Extraction Commands (Vertex AI)

**Extract text from a single video:**
```bash
video-tasker extract data/video.mov --bucket your-gcs-bucket
```

**Extract text from all videos:**
```bash
video-tasker extract-batch --bucket your-gcs-bucket
```

**Convert and extract in one command:**
```bash
video-tasker process data/video.mov --bucket your-gcs-bucket
```

**Extract with custom prompt:**
```bash
video-tasker extract data/video.mov --bucket your-gcs-bucket \
  --prompt "Transcribe all dialogue and describe key visual elements"
```

**Extract as JSON format:**
```bash
video-tasker extract data/video.mov --bucket your-gcs-bucket \
  --output-format json
```

### Command Options

#### `convert` - Convert a single video file

```bash
video-tasker convert [OPTIONS] INPUT_FILE

Options:
  -o, --output PATH        Output file path
  -p, --preset TEXT        Quality preset [high|balanced|web|mobile]
  -f, --overwrite         Overwrite existing output file
  --input-dir PATH        Input directory (default: data)
  --output-dir PATH       Output directory (default: output)
```

#### `batch` - Convert multiple video files

```bash
video-tasker batch [OPTIONS]

Options:
  -p, --pattern TEXT      File pattern to match (e.g., '*.mov')
  --preset TEXT           Quality preset [high|balanced|web|mobile]
  -f, --overwrite        Overwrite existing output files
  --input-dir PATH       Input directory (default: data)
  --output-dir PATH      Output directory (default: output)
```

#### `list` - List available video files

```bash
video-tasker list [OPTIONS]

Options:
  --input-dir PATH       Input directory (default: data)
  -d, --detailed        Show detailed file information
```

#### `extract` - Extract text from a video using Vertex AI

```bash
video-tasker extract [OPTIONS] INPUT_FILE

Options:
  -b, --bucket TEXT      GCS bucket for temporary storage (required)
  -p, --prompt TEXT      Custom prompt for extraction
  --output-format TEXT   Output format [txt|json] (default: txt)
  --output-dir PATH      Output directory (default: output/transcripts)
  --project-id TEXT      Google Cloud project ID (optional)
```

#### `extract-batch` - Extract text from multiple videos

```bash
video-tasker extract-batch [OPTIONS]

Options:
  -b, --bucket TEXT      GCS bucket for temporary storage (required)
  --input-dir PATH       Input directory (default: data)
  --pattern TEXT         File pattern to match (e.g., '*.mov')
  --prompt TEXT          Custom prompt for extraction
  --output-format TEXT   Output format [txt|json] (default: txt)
  --project-id TEXT      Google Cloud project ID (optional)
```

#### `process` - Convert and extract text in one command

```bash
video-tasker process [OPTIONS] INPUT_FILE

Options:
  -b, --bucket TEXT      GCS bucket for temporary storage (required)
  --preset TEXT          Video quality preset (default: balanced)
  --prompt TEXT          Custom prompt for extraction
  --output-format TEXT   Output format [txt|json] (default: txt)
  -f, --overwrite       Overwrite existing files
```

## Quality Presets

| Preset | Description | Video Bitrate | Audio Bitrate | CRF | Best For |
|--------|-------------|---------------|---------------|-----|----------|
| **high** | High quality, larger files | 8 Mbps | 320 kbps | 18 | Archival, editing |
| **balanced** | Balanced quality/size | 4 Mbps | 192 kbps | 23 | General use |
| **web** | Optimized for streaming | 2 Mbps | 128 kbps | 28 | Web uploads |
| **mobile** | Small files for mobile | 1 Mbps | 96 kbps | 30 | Mobile devices |

## Project Structure

```
video-tasker/
├── src/
│   ├── converter/          # Core conversion logic
│   │   ├── video_converter.py
│   │   ├── formats.py
│   │   └── validators.py
│   ├── extractor/          # Text extraction with Vertex AI
│   │   └── video_extractor.py
│   ├── utils/              # Utility functions
│   │   ├── logger.py
│   │   └── file_handler.py
│   └── cli.py              # CLI interface
├── tests/                  # Unit tests
├── config/                 # Configuration files
│   └── settings.yaml
├── data/                   # Input video files
├── output/                 # Output directory
│   ├── videos/            # Converted MP4 files
│   └── transcripts/       # Extracted text files
└── pyproject.toml          # Project configuration
```

## Configuration

The default configuration is stored in `config/settings.yaml`. You can modify:
- Default directories
- Quality presets
- Logging settings
- Processing options
- Vertex AI settings
- Text extraction prompts

### Environment Variables

For text extraction, you can set these optional environment variables:
```bash
# Google Cloud Project ID (optional - uses gcloud config by default)
export GOOGLE_PROJECT_ID=your-project-id

# Path to service account credentials (optional - uses gcloud auth by default)
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run specific test file
pytest tests/test_converter.py
```

### Code Quality

```bash
# Format code
black src tests

# Lint code
ruff src tests

# Type checking
mypy src
```

## Troubleshooting

### FFmpeg not found
Ensure FFmpeg is installed and available in your system PATH:
```bash
ffmpeg -version
```

### gsutil not found
Ensure Google Cloud SDK is installed and authenticated:
```bash
gsutil version
gcloud auth login
```

### Vertex AI API not enabled
Enable the Vertex AI API in your Google Cloud project:
```bash
gcloud services enable aiplatform.googleapis.com
```

### GCS bucket access denied
Ensure you have proper permissions for the GCS bucket:
```bash
gsutil ls gs://your-bucket-name
```

### Permission denied
Ensure you have write permissions for the output directory.

### Conversion fails
Check the logs for detailed error messages. Common issues:
- Corrupted input file
- Insufficient disk space
- Unsupported codec in input file

### Text extraction fails
Common issues:
- No GCS bucket specified
- Vertex AI API not enabled
- Insufficient quota for Vertex AI
- Video file too large (check Vertex AI limits)

## License

MIT License

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request