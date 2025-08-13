# Video Tasker - Quick Start Guide

## 🚀 Fastest Setup

```bash
# 1. Copy and configure environment
cp .env.example .env
# Edit .env and set your bucket name:
# VIDEO_TASKER_BUCKET=your-bucket-name

# 2. Authenticate with Google Cloud
gcloud auth login
gcloud auth application-default login

# 3. Extract text from a video
./vt extract data/video.mkv
```

## 📋 Common Commands

### Using the `vt` wrapper (recommended)
```bash
# Extract text from a single video
./vt extract data/video.mkv

# Extract all videos in data/
./vt batch-extract

# Convert video to MP4
./vt convert data/video.mkv

# Convert + Extract in one step
./vt process data/video.mkv

# List all videos
./vt list

# Create GitHub issue from video (NEW!)
./vt create-issue bug-video.mkv --dry-run

# Create issue in different repo (for monorepos/separate trackers)
./vt create-issue bug.mkv --issue-repo company/issues
```

### Using environment variables
```bash
# Set bucket once in .env or shell
export VIDEO_TASKER_BUCKET=my-bucket

# Now you don't need --bucket flag
./vt extract data/video.mkv
```

### Direct uv commands (if needed)
```bash
# With environment variable
uv run python -m src.cli extract data/video.mkv

# With explicit bucket
uv run python -m src.cli extract data/video.mkv --bucket my-bucket

# With custom prompt
uv run python -m src.cli extract data/video.mkv \
  --prompt "Focus on technical issues mentioned"
```

## 🔧 Troubleshooting

### "Service agents are being provisioned"
- **Solution**: Wait 2-3 minutes after first use, then retry
- This happens when Vertex AI is first enabled

### "Model not found"
- **Solution**: Use `gemini-2.0-flash-001` or check available models
- Update model in `config/settings.yaml` or use different model

### "Permission denied"
- **Solution**: 
  ```bash
  # Enable API
  gcloud services enable aiplatform.googleapis.com
  
  # Re-authenticate
  gcloud auth application-default login
  ```

### "Bucket not found"
- **Solution**:
  ```bash
  # Check bucket exists
  gsutil ls gs://your-bucket
  
  # Create if needed
  gsutil mb gs://your-bucket
  ```

## 💡 Pro Tips

1. **Set defaults once**: Use `.env` file for bucket and other settings
2. **Batch processing**: Use `./vt batch-extract` for multiple files
3. **Custom prompts**: Save common prompts in `config/settings.yaml`
4. **Output formats**: Add `--output-format json` for structured data

## 📁 File Organization

```
video-tasker/
├── data/           # Put your input videos here
├── output/
│   ├── videos/     # Converted MP4 files
│   └── transcripts/# Extracted text files
├── .env           # Your configuration (create from .env.example)
└── vt             # Quick command wrapper
```