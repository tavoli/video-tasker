"""Command-line interface for the video converter."""

import sys
import os
from pathlib import Path
from typing import Optional
import subprocess
import json
import tempfile
import click
from colorama import init, Fore, Style
import yaml
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from .converter import VideoConverter, SUPPORTED_INPUT_FORMATS
from .converter.formats import list_available_presets, CODEC_PRESETS
from .converter.validators import validate_ffmpeg_installation
from .extractor import VideoTextExtractor
from .utils import setup_logging

init(autoreset=True)

# Define preset choices as a constant to avoid Click decorator evaluation issues
PRESET_CHOICES = list(CODEC_PRESETS.keys())


@click.group()
@click.option(
    "--log-level",
    default="INFO",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR"]),
    help="Set logging level",
)
@click.option(
    "--log-file",
    type=click.Path(),
    help="Path to log file",
)
@click.pass_context
def main(ctx: click.Context, log_level: str, log_file: Optional[str]) -> None:
    """Video Tasker - Convert MOV and MKV files to MP4 format."""
    setup_logging(level=log_level, log_file=log_file)
    
    if not validate_ffmpeg_installation():
        click.echo(
            f"{Fore.RED}Error: FFmpeg is not installed or not accessible.{Style.RESET_ALL}"
        )
        click.echo(
            "Please install FFmpeg from: https://ffmpeg.org/download.html"
        )
        sys.exit(1)
    
    ctx.ensure_object(dict)


@main.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="Output file path (default: output/<input_name>.mp4)",
)
@click.option(
    "--preset",
    "-p",
    default="balanced",
    type=click.Choice(PRESET_CHOICES),
    help="Quality preset",
)
@click.option(
    "--overwrite",
    "-f",
    is_flag=True,
    help="Overwrite existing output file",
)
@click.option(
    "--input-dir",
    default="data",
    type=click.Path(),
    help="Input directory (default: data)",
)
@click.option(
    "--output-dir",
    default="output",
    type=click.Path(),
    help="Output directory (default: output)",
)
def convert(
    input_file: str,
    output: Optional[str],
    preset: str,
    overwrite: bool,
    input_dir: str,
    output_dir: str,
) -> None:
    """Convert a single video file to MP4 format."""
    converter = VideoConverter(
        input_dir=input_dir,
        output_dir=output_dir,
        preset=preset,
        overwrite=overwrite,
    )
    
    click.echo(f"{Fore.CYAN}Converting: {input_file}{Style.RESET_ALL}")
    click.echo(f"Preset: {preset} - {CODEC_PRESETS[preset]['description']}")
    
    success = converter.convert_single(input_file, output)
    
    if success:
        click.echo(f"{Fore.GREEN}✓ Conversion completed successfully!{Style.RESET_ALL}")
    else:
        click.echo(f"{Fore.RED}✗ Conversion failed!{Style.RESET_ALL}")
        sys.exit(1)


@main.command()
@click.option(
    "--pattern",
    "-p",
    help="File pattern to match (e.g., '*.mov')",
)
@click.option(
    "--preset",
    default="balanced",
    type=click.Choice(PRESET_CHOICES),
    help="Quality preset",
)
@click.option(
    "--overwrite",
    "-f",
    is_flag=True,
    help="Overwrite existing output files",
)
@click.option(
    "--input-dir",
    default="data",
    type=click.Path(exists=True),
    help="Input directory (default: data)",
)
@click.option(
    "--output-dir",
    default="output",
    type=click.Path(),
    help="Output directory (default: output)",
)
def batch(
    pattern: Optional[str],
    preset: str,
    overwrite: bool,
    input_dir: str,
    output_dir: str,
) -> None:
    """Convert all video files in the input directory."""
    converter = VideoConverter(
        input_dir=input_dir,
        output_dir=output_dir,
        preset=preset,
        overwrite=overwrite,
    )
    
    click.echo(f"{Fore.CYAN}Starting batch conversion...{Style.RESET_ALL}")
    click.echo(f"Input directory: {input_dir}")
    click.echo(f"Output directory: {output_dir}")
    click.echo(f"Preset: {preset} - {CODEC_PRESETS[preset]['description']}")
    
    if pattern:
        click.echo(f"Pattern: {pattern}")
    
    results = converter.convert_batch(input_pattern=pattern)
    
    if not results:
        click.echo(f"{Fore.YELLOW}No video files found to convert.{Style.RESET_ALL}")
        return
    
    successful = sum(1 for success in results.values() if success)
    failed = len(results) - successful
    
    click.echo(f"\n{Fore.CYAN}Batch conversion summary:{Style.RESET_ALL}")
    click.echo(f"{Fore.GREEN}✓ Successful: {successful}{Style.RESET_ALL}")
    
    if failed > 0:
        click.echo(f"{Fore.RED}✗ Failed: {failed}{Style.RESET_ALL}")
        for file_path, success in results.items():
            if not success:
                click.echo(f"  - {file_path}")


@main.command("list")
@click.option(
    "--input-dir",
    default="data",
    type=click.Path(exists=True),
    help="Input directory (default: data)",
)
@click.option(
    "--detailed",
    "-d",
    is_flag=True,
    help="Show detailed file information",
)
def list_videos(input_dir: str, detailed: bool) -> None:
    """List all available video files for conversion."""
    converter = VideoConverter(input_dir=input_dir)
    files = converter.list_available_files()
    
    if not files:
        click.echo(
            f"{Fore.YELLOW}No video files found in {input_dir}{Style.RESET_ALL}"
        )
        return
    
    click.echo(
        f"{Fore.CYAN}Found {len(files)} video file(s) in {input_dir}:{Style.RESET_ALL}"
    )
    
    for file_info in files:
        click.echo(f"\n{Fore.GREEN}• {file_info['name']}{Style.RESET_ALL}")
        
        if detailed:
            click.echo(f"  Path: {file_info['path']}")
            click.echo(f"  Size: {file_info['size_mb']:.2f} MB")
            click.echo(f"  Duration: {file_info['duration_seconds']:.1f} seconds")
            click.echo(f"  Resolution: {file_info['resolution']}")
            click.echo(f"  Codec: {file_info['codec']}")


@main.command()
def presets() -> None:
    """List all available quality presets."""
    click.echo(f"{Fore.CYAN}Available quality presets:{Style.RESET_ALL}\n")
    
    presets = list_available_presets()
    for preset in presets:
        click.echo(f"{Fore.GREEN}• {preset['name']}{Style.RESET_ALL}")
        click.echo(f"  {preset['description']}")
        click.echo(f"  Video: {preset['video_codec']} @ {preset['video_bitrate']}")
        if preset['crf']:
            click.echo(f"  CRF: {preset['crf']}")
        click.echo()


@main.command()
def info() -> None:
    """Show information about supported formats."""
    click.echo(f"{Fore.CYAN}Video Tasker - Format Information{Style.RESET_ALL}\n")
    
    click.echo(f"{Fore.GREEN}Supported input formats:{Style.RESET_ALL}")
    for fmt in SUPPORTED_INPUT_FORMATS:
        click.echo(f"  • {fmt.upper()}")
    
    click.echo(f"\n{Fore.GREEN}Output format:{Style.RESET_ALL}")
    click.echo("  • MP4 (H.264/AAC)")
    
    click.echo(f"\n{Fore.GREEN}Quality presets:{Style.RESET_ALL}")
    for name, settings in CODEC_PRESETS.items():
        click.echo(f"  • {name}: {settings['description']}")


@main.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "--bucket",
    "-b",
    envvar="VIDEO_TASKER_BUCKET",
    help="GCS bucket name for temporary storage (env: VIDEO_TASKER_BUCKET)",
)
@click.option(
    "--prompt",
    "-p",
    help="Custom prompt for text extraction",
)
@click.option(
    "--output-format",
    type=click.Choice(["txt", "json"]),
    default="txt",
    help="Output format for extracted text",
)
@click.option(
    "--output-dir",
    default="output/transcripts",
    type=click.Path(),
    help="Output directory for transcripts",
)
@click.option(
    "--project-id",
    help="Google Cloud project ID (optional, uses gcloud config by default)",
)
def extract(
    input_file: str,
    bucket: Optional[str],
    prompt: Optional[str],
    output_format: str,
    output_dir: str,
    project_id: Optional[str],
) -> None:
    """Extract text from a video file using Vertex AI."""
    if not bucket:
        click.echo(f"{Fore.RED}Error: No bucket specified. Use --bucket or set VIDEO_TASKER_BUCKET environment variable.{Style.RESET_ALL}")
        sys.exit(1)
    
    try:
        # Load config for default prompt if not provided
        if not prompt:
            config_path = Path("config/settings.yaml")
            if config_path.exists():
                with open(config_path) as f:
                    config = yaml.safe_load(f)
                    prompt = config.get("extraction", {}).get("default_prompt")
        
        extractor = VideoTextExtractor(project_id=project_id)
        
        # Check gsutil
        if not extractor.check_gsutil():
            click.echo(
                f"{Fore.RED}Error: gsutil not available or not authenticated.{Style.RESET_ALL}"
            )
            click.echo("Please install Google Cloud SDK and authenticate with: gcloud auth login")
            sys.exit(1)
        
        click.echo(f"{Fore.CYAN}Extracting text from: {input_file}{Style.RESET_ALL}")
        click.echo(f"Using bucket: {bucket}")
        
        result = extractor.extract_text(input_file, bucket, prompt)
        
        output_path = extractor.save_extraction(result, output_dir, output_format)
        
        click.echo(f"{Fore.GREEN}✓ Text extraction completed!{Style.RESET_ALL}")
        click.echo(f"Output saved to: {output_path}")
        
        # Show preview of extracted text
        if output_format == "txt":
            text = result["extracted_text"]
            preview = text[:500] + "..." if len(text) > 500 else text
            click.echo(f"\n{Fore.CYAN}Preview:{Style.RESET_ALL}")
            click.echo(preview)
            
    except Exception as e:
        click.echo(f"{Fore.RED}✗ Extraction failed: {e}{Style.RESET_ALL}")
        sys.exit(1)


@main.command()
@click.option(
    "--bucket",
    "-b",
    envvar="VIDEO_TASKER_BUCKET",
    help="GCS bucket name for temporary storage (env: VIDEO_TASKER_BUCKET)",
)
@click.option(
    "--input-dir",
    default="data",
    type=click.Path(exists=True),
    help="Input directory (default: data)",
)
@click.option(
    "--pattern",
    help="File pattern to match (e.g., '*.mov')",
)
@click.option(
    "--prompt",
    help="Custom prompt for text extraction",
)
@click.option(
    "--output-format",
    type=click.Choice(["txt", "json"]),
    default="txt",
    help="Output format for extracted text",
)
@click.option(
    "--output-dir",
    default="output/transcripts",
    type=click.Path(),
    help="Output directory for transcripts",
)
@click.option(
    "--project-id",
    help="Google Cloud project ID (optional)",
)
def extract_batch(
    bucket: Optional[str],
    input_dir: str,
    pattern: Optional[str],
    prompt: Optional[str],
    output_format: str,
    output_dir: str,
    project_id: Optional[str],
) -> None:
    """Extract text from all video files in the input directory."""
    if not bucket:
        click.echo(f"{Fore.RED}Error: No bucket specified. Use --bucket or set VIDEO_TASKER_BUCKET environment variable.{Style.RESET_ALL}")
        sys.exit(1)
    
    try:
        # Load config for default prompt if not provided
        if not prompt:
            config_path = Path("config/settings.yaml")
            if config_path.exists():
                with open(config_path) as f:
                    config = yaml.safe_load(f)
                    prompt = config.get("extraction", {}).get("default_prompt")
        
        extractor = VideoTextExtractor(project_id=project_id)
        
        # Check gsutil
        if not extractor.check_gsutil():
            click.echo(
                f"{Fore.RED}Error: gsutil not available or not authenticated.{Style.RESET_ALL}"
            )
            sys.exit(1)
        
        # Find video files
        input_path = Path(input_dir)
        video_files = []
        
        if pattern:
            video_files = list(input_path.glob(pattern))
        else:
            for ext in ["mov", "mkv", "mp4"]:
                video_files.extend(input_path.glob(f"*.{ext}"))
                video_files.extend(input_path.glob(f"*.{ext.upper()}"))
        
        if not video_files:
            click.echo(f"{Fore.YELLOW}No video files found in {input_dir}{Style.RESET_ALL}")
            return
        
        click.echo(f"{Fore.CYAN}Extracting text from {len(video_files)} video(s)...{Style.RESET_ALL}")
        click.echo(f"Using bucket: {bucket}")
        
        successful = 0
        failed = 0
        
        for video_file in video_files:
            try:
                click.echo(f"\nProcessing: {video_file.name}")
                result = extractor.extract_text(str(video_file), bucket, prompt)
                output_path = extractor.save_extraction(result, output_dir, output_format)
                click.echo(f"{Fore.GREEN}✓ Extracted: {output_path}{Style.RESET_ALL}")
                successful += 1
            except Exception as e:
                click.echo(f"{Fore.RED}✗ Failed: {e}{Style.RESET_ALL}")
                failed += 1
        
        click.echo(f"\n{Fore.CYAN}Batch extraction summary:{Style.RESET_ALL}")
        click.echo(f"{Fore.GREEN}✓ Successful: {successful}{Style.RESET_ALL}")
        if failed > 0:
            click.echo(f"{Fore.RED}✗ Failed: {failed}{Style.RESET_ALL}")
            
    except Exception as e:
        click.echo(f"{Fore.RED}✗ Batch extraction failed: {e}{Style.RESET_ALL}")
        sys.exit(1)


def _load_course_prompt() -> str:
    """Load the course extraction prompt from file."""
    prompt_path = Path(__file__).parent.parent / "prompts" / "course_extractor.txt"
    if prompt_path.exists():
        with open(prompt_path, "r") as f:
            return f.read()
    # Fallback prompt
    return (
        "Extract and transcribe this educational video lesson completely. "
        "Include all spoken content, on-screen text, slide content, code snippets, "
        "and key takeaways. Format with markdown headers for each section."
    )


@main.command("extract-course")
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "--bucket",
    "-b",
    envvar="VIDEO_TASKER_BUCKET",
    help="GCS bucket name for temporary storage (env: VIDEO_TASKER_BUCKET)",
)
@click.option(
    "--output-format",
    type=click.Choice(["txt", "json"]),
    default="txt",
    help="Output format for extracted text",
)
@click.option(
    "--output-dir",
    default="output/courses",
    type=click.Path(),
    help="Output directory for course transcripts",
)
@click.option(
    "--project-id",
    help="Google Cloud project ID (optional, uses gcloud config by default)",
)
def extract_course(
    input_file: str,
    bucket: Optional[str],
    output_format: str,
    output_dir: str,
    project_id: Optional[str],
) -> None:
    """Extract course content from a video (optimized for educational content)."""
    if not bucket:
        click.echo(f"{Fore.RED}Error: No bucket specified. Use --bucket or set VIDEO_TASKER_BUCKET environment variable.{Style.RESET_ALL}")
        sys.exit(1)

    try:
        prompt = _load_course_prompt()
        extractor = VideoTextExtractor(project_id=project_id)

        if not extractor.check_gsutil():
            click.echo(
                f"{Fore.RED}Error: gsutil not available or not authenticated.{Style.RESET_ALL}"
            )
            click.echo("Please install Google Cloud SDK and authenticate with: gcloud auth login")
            sys.exit(1)

        click.echo(f"{Fore.CYAN}Extracting course content from: {input_file}{Style.RESET_ALL}")
        click.echo(f"Using bucket: {bucket}")
        click.echo(f"{Fore.YELLOW}Using course-optimized prompt for better slide/teaching extraction{Style.RESET_ALL}")

        result = extractor.extract_text(input_file, bucket, prompt)
        output_path = extractor.save_extraction(result, output_dir, output_format)

        click.echo(f"{Fore.GREEN}✓ Course extraction completed!{Style.RESET_ALL}")
        click.echo(f"Output saved to: {output_path}")

        # Show preview
        if output_format == "txt":
            text = result["extracted_text"]
            preview = text[:500] + "..." if len(text) > 500 else text
            click.echo(f"\n{Fore.CYAN}Preview:{Style.RESET_ALL}")
            click.echo(preview)

    except Exception as e:
        click.echo(f"{Fore.RED}✗ Course extraction failed: {e}{Style.RESET_ALL}")
        sys.exit(1)


@main.command("extract-course-batch")
@click.option(
    "--bucket",
    "-b",
    envvar="VIDEO_TASKER_BUCKET",
    help="GCS bucket name for temporary storage (env: VIDEO_TASKER_BUCKET)",
)
@click.option(
    "--input-dir",
    default="data",
    type=click.Path(exists=True),
    help="Input directory (default: data)",
)
@click.option(
    "--pattern",
    help="File pattern to match (e.g., '*.mp4')",
)
@click.option(
    "--output-format",
    type=click.Choice(["txt", "json"]),
    default="txt",
    help="Output format for extracted text",
)
@click.option(
    "--output-dir",
    default="output/courses",
    type=click.Path(),
    help="Output directory for course transcripts",
)
@click.option(
    "--project-id",
    help="Google Cloud project ID (optional)",
)
def extract_course_batch(
    bucket: Optional[str],
    input_dir: str,
    pattern: Optional[str],
    output_format: str,
    output_dir: str,
    project_id: Optional[str],
) -> None:
    """Extract course content from all videos in a directory."""
    if not bucket:
        click.echo(f"{Fore.RED}Error: No bucket specified. Use --bucket or set VIDEO_TASKER_BUCKET environment variable.{Style.RESET_ALL}")
        sys.exit(1)

    try:
        prompt = _load_course_prompt()
        extractor = VideoTextExtractor(project_id=project_id)

        if not extractor.check_gsutil():
            click.echo(
                f"{Fore.RED}Error: gsutil not available or not authenticated.{Style.RESET_ALL}"
            )
            sys.exit(1)

        # Find video files
        input_path = Path(input_dir)
        video_files = []

        if pattern:
            video_files = list(input_path.glob(pattern))
        else:
            for ext in ["mov", "mkv", "mp4"]:
                video_files.extend(input_path.glob(f"*.{ext}"))
                video_files.extend(input_path.glob(f"*.{ext.upper()}"))

        # Sort by name for consistent ordering
        video_files = sorted(video_files, key=lambda x: x.name)

        if not video_files:
            click.echo(f"{Fore.YELLOW}No video files found in {input_dir}{Style.RESET_ALL}")
            return

        # Filter out already processed files
        output_path_obj = Path(output_dir)
        pending_files = []
        skipped = 0
        for vf in video_files:
            output_file = output_path_obj / f"{vf.stem}.{output_format}"
            if output_file.exists():
                skipped += 1
            else:
                pending_files.append(vf)

        if skipped > 0:
            click.echo(f"{Fore.YELLOW}Skipping {skipped} already processed video(s){Style.RESET_ALL}")

        if not pending_files:
            click.echo(f"{Fore.GREEN}All videos already processed!{Style.RESET_ALL}")
            return

        click.echo(f"{Fore.CYAN}Extracting course content from {len(pending_files)} video(s)...{Style.RESET_ALL}")
        click.echo(f"Using bucket: {bucket}")
        click.echo(f"{Fore.YELLOW}Using course-optimized prompt for better slide/teaching extraction{Style.RESET_ALL}")

        successful = 0
        failed = 0

        for i, video_file in enumerate(pending_files, 1):
            try:
                click.echo(f"\n[{i}/{len(pending_files)}] Processing: {video_file.name}")
                result = extractor.extract_text(str(video_file), bucket, prompt)
                output_path = extractor.save_extraction(result, output_dir, output_format)
                click.echo(f"{Fore.GREEN}✓ Extracted: {output_path}{Style.RESET_ALL}")
                successful += 1
            except Exception as e:
                click.echo(f"{Fore.RED}✗ Failed: {e}{Style.RESET_ALL}")
                failed += 1

        click.echo(f"\n{Fore.CYAN}Batch course extraction summary:{Style.RESET_ALL}")
        click.echo(f"{Fore.GREEN}✓ Successful: {successful}{Style.RESET_ALL}")
        click.echo(f"{Fore.YELLOW}⊘ Skipped: {skipped}{Style.RESET_ALL}")
        if failed > 0:
            click.echo(f"{Fore.RED}✗ Failed: {failed}{Style.RESET_ALL}")

    except Exception as e:
        click.echo(f"{Fore.RED}✗ Batch course extraction failed: {e}{Style.RESET_ALL}")
        sys.exit(1)


@main.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "--bucket",
    "-b",
    envvar="VIDEO_TASKER_BUCKET",
    help="GCS bucket name for temporary storage (env: VIDEO_TASKER_BUCKET)",
)
@click.option(
    "--preset",
    default="balanced",
    type=click.Choice(PRESET_CHOICES),
    help="Quality preset for video conversion",
)
@click.option(
    "--prompt",
    help="Custom prompt for text extraction",
)
@click.option(
    "--output-format",
    type=click.Choice(["txt", "json"]),
    default="txt",
    help="Output format for extracted text",
)
@click.option(
    "--overwrite",
    "-f",
    is_flag=True,
    help="Overwrite existing files",
)
def process(
    input_file: str,
    bucket: Optional[str],
    preset: str,
    prompt: Optional[str],
    output_format: str,
    overwrite: bool,
) -> None:
    """Convert video to MP4 and extract text in one command."""
    if not bucket:
        click.echo(f"{Fore.RED}Error: No bucket specified. Use --bucket or set VIDEO_TASKER_BUCKET environment variable.{Style.RESET_ALL}")
        sys.exit(1)
    
    click.echo(f"{Fore.CYAN}Processing: {input_file}{Style.RESET_ALL}")
    
    # Step 1: Convert to MP4
    converter = VideoConverter(preset=preset, overwrite=overwrite)
    
    input_path = Path(input_file)
    output_video = Path("output/videos") / f"{input_path.stem}.mp4"
    output_video.parent.mkdir(parents=True, exist_ok=True)
    
    click.echo(f"\n{Fore.CYAN}Step 1: Converting to MP4...{Style.RESET_ALL}")
    success = converter.convert_single(input_file, str(output_video))
    
    if not success:
        click.echo(f"{Fore.RED}✗ Video conversion failed!{Style.RESET_ALL}")
        sys.exit(1)
    
    click.echo(f"{Fore.GREEN}✓ Video converted: {output_video}{Style.RESET_ALL}")
    
    # Step 2: Extract text
    click.echo(f"\n{Fore.CYAN}Step 2: Extracting text...{Style.RESET_ALL}")
    
    try:
        # Load config for default prompt if not provided
        if not prompt:
            config_path = Path("config/settings.yaml")
            if config_path.exists():
                with open(config_path) as f:
                    config = yaml.safe_load(f)
                    prompt = config.get("extraction", {}).get("default_prompt")
        
        extractor = VideoTextExtractor()
        
        # Use the converted MP4 for extraction
        result = extractor.extract_text(str(output_video), bucket, prompt)
        
        output_path = extractor.save_extraction(
            result, "output/transcripts", output_format
        )
        
        click.echo(f"{Fore.GREEN}✓ Text extracted: {output_path}{Style.RESET_ALL}")
        
        click.echo(f"\n{Fore.GREEN}✓ Processing complete!{Style.RESET_ALL}")
        click.echo(f"  Video: {output_video}")
        click.echo(f"  Transcript: {output_path}")
        
    except Exception as e:
        click.echo(f"{Fore.RED}✗ Text extraction failed: {e}{Style.RESET_ALL}")
        click.echo(f"Note: Video was converted successfully to: {output_video}")
        sys.exit(1)


@main.command("create-issue")
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "--project-dir",
    "-d",
    default=".",
    type=click.Path(exists=True),
    help="Target project directory to analyze (default: current directory)",
)
@click.option(
    "--repo",
    "-r",
    help="GitHub repository for issues (owner/name). Auto-detects from git if not provided",
)
@click.option(
    "--issue-repo",
    help="Alternative repo for issue creation if different from code repo (owner/name)",
)
@click.option(
    "--code-repo",
    help="Code repository for context (owner/name). Auto-detects from git if not provided",
)
@click.option(
    "--labels",
    "-l",
    multiple=True,
    help="Labels to add to the issue",
)
@click.option(
    "--assignee",
    "-a",
    help="Assign issue to user (use @me for self)",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Preview issue without creating it",
)
@click.option(
    "--bucket",
    "-b",
    envvar="VIDEO_TASKER_BUCKET",
    help="GCS bucket for video extraction if input is video",
)
@click.option(
    "--timeout",
    default=180,
    help="Timeout for Claude analysis in seconds (default: 180)",
)
@click.option(
    "--quick",
    is_flag=True,
    help="Quick mode: Skip file searching for faster analysis",
)
@click.option(
    "--debug",
    is_flag=True,
    help="Debug mode: Show Claude's raw response",
)
@click.option(
    "--open",
    "open_browser",
    is_flag=True,
    help="Open the created issue in your browser",
)
@click.option(
    "--skip-labels",
    is_flag=True,
    help="Skip adding labels if they don't exist in the repo",
)
def create_issue(
    input_file: str,
    project_dir: str,
    repo: Optional[str],
    issue_repo: Optional[str],
    code_repo: Optional[str],
    labels: tuple,
    assignee: Optional[str],
    dry_run: bool,
    bucket: Optional[str],
    timeout: int,
    quick: bool,
    debug: bool,
    open_browser: bool,
    skip_labels: bool,
) -> None:
    """Create a GitHub issue from a video or transcript file.
    
    This command analyzes a video/transcript in the context of a project
    and creates a detailed GitHub issue with file references.
    """
    input_path = Path(input_file)
    
    # Determine if input is video or transcript
    video_extensions = {".mp4", ".mov", ".mkv", ".avi", ".webm"}
    is_video = input_path.suffix.lower() in video_extensions
    
    click.echo(f"{Fore.CYAN}Creating issue from: {input_file}{Style.RESET_ALL}")
    click.echo(f"Project directory: {project_dir}")
    
    transcript_text = ""
    
    # Extract transcript if input is video
    if is_video:
        if not bucket:
            click.echo(
                f"{Fore.RED}Error: Bucket required for video extraction. "
                f"Use --bucket or set VIDEO_TASKER_BUCKET{Style.RESET_ALL}"
            )
            sys.exit(1)
        
        click.echo(f"{Fore.CYAN}Extracting transcript from video...{Style.RESET_ALL}")
        
        try:
            from .extractor import VideoTextExtractor
            
            extractor = VideoTextExtractor()
            result = extractor.extract_text(str(input_path), bucket)
            transcript_text = result["extracted_text"]
            
            # Save transcript for reference
            transcript_dir = Path("output/transcripts")
            transcript_dir.mkdir(parents=True, exist_ok=True)
            transcript_file = transcript_dir / f"{input_path.stem}_issue.txt"
            with open(transcript_file, "w") as f:
                f.write(transcript_text)
            
            click.echo(f"{Fore.GREEN}✓ Transcript extracted{Style.RESET_ALL}")
            
        except Exception as e:
            click.echo(f"{Fore.RED}✗ Video extraction failed: {e}{Style.RESET_ALL}")
            sys.exit(1)
    else:
        # Read existing transcript
        try:
            with open(input_path, "r") as f:
                transcript_text = f.read()
        except Exception as e:
            click.echo(f"{Fore.RED}✗ Failed to read transcript: {e}{Style.RESET_ALL}")
            sys.exit(1)
    
    # Determine which repo to use for issues
    # Priority: --issue-repo > --repo > auto-detect
    target_issue_repo = issue_repo or repo
    
    # Auto-detect code repo if not provided
    detected_repo = None
    if not code_repo:
        try:
            result = subprocess.run(
                ["git", "remote", "get-url", "origin"],
                cwd=project_dir,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                remote_url = result.stdout.strip()
                # Parse GitHub repo from URL
                if "github.com" in remote_url:
                    if remote_url.startswith("git@"):
                        # SSH format: git@github.com:owner/repo.git
                        detected_repo = remote_url.split(":")[-1].replace(".git", "")
                    else:
                        # HTTPS format: https://github.com/owner/repo.git
                        detected_repo = "/".join(remote_url.split("/")[-2:]).replace(".git", "")
                    code_repo = detected_repo
                    click.echo(f"Auto-detected code repo: {code_repo}")
        except Exception:
            pass
    
    # Use detected repo for issues if no explicit issue repo specified
    if not target_issue_repo and detected_repo:
        target_issue_repo = detected_repo
        click.echo(f"Using code repo for issues: {target_issue_repo}")
    
    # Show warning if different repos
    if issue_repo and code_repo and issue_repo != code_repo:
        click.echo(f"{Fore.CYAN}Note: Creating issue in {issue_repo} (code from {code_repo}){Style.RESET_ALL}")
    
    if not target_issue_repo and not dry_run:
        click.echo(
            f"{Fore.YELLOW}Warning: No issue repo specified and couldn't auto-detect. "
            f"Use --repo or --issue-repo flag{Style.RESET_ALL}"
        )
    
    # Create prompt for Claude
    if quick:
        prompt_file = Path(__file__).parent.parent / "prompts" / "issue_generator_quick.txt"
    else:
        prompt_file = Path(__file__).parent.parent / "prompts" / "issue_generator.txt"
    
    if prompt_file.exists():
        with open(prompt_file, "r") as f:
            prompt_template = f.read()
    else:
        # Default prompt if template doesn't exist
        prompt_template = """Analyze this transcript about a software issue or feature request.

TRANSCRIPT:
{transcript}

PROJECT CONTEXT:
The project is located at: {project_dir}
Repository: {repo}

TASKS:
1. Identify the main issue/feature from the transcript
2. Determine if this is a bug report, feature request, or documentation issue
3. Generate a clear, concise issue title (max 80 chars)
4. Write a detailed issue body with:
   - Summary of the problem/request
   - Steps to reproduce (if bug)
   - Expected behavior
   - Actual behavior (if bug)
   - Suggested solution or implementation approach
   - Any relevant context from the transcript
5. Suggest 2-3 appropriate labels

Output as JSON with this structure:
{{
  "title": "Clear, actionable issue title",
  "body": "Detailed issue description",
  "labels": ["bug", "frontend"],
  "type": "bug|feature|documentation"
}}"""
    
    prompt = prompt_template.format(
        transcript=transcript_text,
        project_dir=project_dir,
        repo=code_repo or "unknown",
    )
    
    # Call Claude to analyze and generate issue
    if quick:
        click.echo(f"{Fore.CYAN}Analyzing with Claude (quick mode)...{Style.RESET_ALL}")
    else:
        click.echo(f"{Fore.CYAN}Analyzing with Claude (this may take up to {timeout} seconds)...{Style.RESET_ALL}")
        click.echo(f"{Fore.YELLOW}Tip: Use --quick for faster analysis without file searching{Style.RESET_ALL}")
    
    try:
        # Write prompt to temporary file for piping
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as tmp:
            tmp.write(prompt)
            tmp_path = tmp.name
        
        # Call Claude with project context
        claude_prompt = (
            "Analyze this transcript and generate a GitHub issue. "
            "You MUST output ONLY a valid JSON object with these keys: title, body, labels, type, affected_files. "
            "Do not include any text before or after the JSON."
        )
        
        claude_cmd = [
            "claude",
            "-p",
            "--add-dir", project_dir,
            claude_prompt
        ]
        
        with open(tmp_path, "r") as f:
            result = subprocess.run(
                claude_cmd,
                stdin=f,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        
        os.unlink(tmp_path)  # Clean up temp file
        
        if result.returncode != 0:
            click.echo(f"{Fore.RED}✗ Claude analysis failed: {result.stderr}{Style.RESET_ALL}")
            if debug:
                click.echo(f"{Fore.YELLOW}Debug - stderr: {result.stderr}{Style.RESET_ALL}")
                click.echo(f"{Fore.YELLOW}Debug - stdout: {result.stdout}{Style.RESET_ALL}")
            sys.exit(1)
        
        # Debug mode: show raw response
        if debug:
            click.echo(f"\n{Fore.YELLOW}Debug - Claude's raw response:{Style.RESET_ALL}")
            click.echo(result.stdout)
            click.echo(f"{Fore.YELLOW}--- End of raw response ---{Style.RESET_ALL}\n")
        
        # Parse Claude's response
        issue_data = None
        try:
            # First try direct JSON parsing
            issue_data = json.loads(result.stdout)
        except json.JSONDecodeError:
            # Try to extract JSON from response
            import re
            # Look for JSON object in the response
            json_patterns = [
                r'\{[^{}]*"title"[^{}]*\}',  # Simple JSON object
                r'\{.*?"title".*?\}(?=\s*$)',  # JSON at end
                r'```json\s*(\{.*?\})\s*```',  # JSON in code block
                r'\{.*\}',  # Any JSON object
            ]
            
            for pattern in json_patterns:
                json_match = re.search(pattern, result.stdout, re.DOTALL)
                if json_match:
                    try:
                        json_str = json_match.group(1) if '```' in pattern else json_match.group()
                        issue_data = json.loads(json_str)
                        if debug:
                            click.echo(f"{Fore.GREEN}Debug - Successfully extracted JSON with pattern: {pattern}{Style.RESET_ALL}")
                        break
                    except (json.JSONDecodeError, IndexError):
                        continue
            
            if not issue_data:
                click.echo(f"{Fore.RED}✗ Failed to parse Claude's response as JSON{Style.RESET_ALL}")
                click.echo(f"{Fore.YELLOW}Tip: Use --debug to see the raw response{Style.RESET_ALL}")
                if not debug:
                    # Show a snippet of the response
                    response_snippet = result.stdout[:500] + "..." if len(result.stdout) > 500 else result.stdout
                    click.echo(f"Response snippet: {response_snippet}")
                sys.exit(1)
        
        # Validate the response has required fields
        if not isinstance(issue_data, dict):
            click.echo(f"{Fore.RED}✗ Invalid response format - expected JSON object{Style.RESET_ALL}")
            sys.exit(1)
        
        # Set defaults for missing fields
        if not issue_data.get('title'):
            issue_data['title'] = 'Issue from video transcript'
        if not issue_data.get('body'):
            issue_data['body'] = f'Issue generated from: {input_file}\n\nNo detailed description was generated.'
        if not issue_data.get('labels'):
            issue_data['labels'] = []
        if not issue_data.get('type'):
            issue_data['type'] = 'unknown'
        
        # Display the issue
        click.echo(f"\n{Fore.GREEN}Generated Issue:{Style.RESET_ALL}")
        click.echo(f"{Fore.CYAN}Title:{Style.RESET_ALL} {issue_data.get('title', 'No title')}")
        click.echo(f"{Fore.CYAN}Type:{Style.RESET_ALL} {issue_data.get('type', 'unknown')}")
        click.echo(f"{Fore.CYAN}Complexidade:{Style.RESET_ALL} {issue_data.get('complexity', 'N/A')}")
        click.echo(f"{Fore.CYAN}Labels:{Style.RESET_ALL} {', '.join(issue_data.get('labels', []))}")
        click.echo(f"\n{Fore.CYAN}Body:{Style.RESET_ALL}")
        click.echo(issue_data.get('body', 'No body'))
        
        # Create the issue if not dry-run
        if not dry_run:
            if not target_issue_repo:
                click.echo(f"\n{Fore.YELLOW}Skipping issue creation (no repo specified){Style.RESET_ALL}")
                return
            
            click.echo(f"\n{Fore.CYAN}Creating GitHub issue in {target_issue_repo}...{Style.RESET_ALL}")
            
            # Build gh command
            gh_cmd = [
                "gh", "issue", "create",
                "--repo", target_issue_repo,
                "--title", issue_data.get('title', 'Issue from video'),
                "--body", issue_data.get('body', 'No description'),
            ]
            
            # Add labels
            all_labels = list(labels) + issue_data.get('labels', [])
            
            if all_labels and not skip_labels:
                # Get available labels in the repo
                check_labels_cmd = ["gh", "label", "list", "--repo", target_issue_repo, "--limit", "100", "--json", "name"]
                labels_result = subprocess.run(check_labels_cmd, capture_output=True, text=True, cwd=project_dir)
                
                available_labels = {}  # Map of lowercase to actual label name
                if labels_result.returncode == 0:
                    try:
                        label_list = json.loads(labels_result.stdout)
                        # Create a mapping of lowercase label to actual label name
                        for l in label_list:
                            available_labels[l['name'].lower()] = l['name']
                        if debug:
                            click.echo(f"{Fore.YELLOW}Debug - Available labels in {target_issue_repo}: {', '.join(available_labels.values())}{Style.RESET_ALL}")
                    except Exception as e:
                        if debug:
                            click.echo(f"{Fore.YELLOW}Debug - Error parsing labels: {e}{Style.RESET_ALL}")
                
                if available_labels:
                    # Only add labels that exist in the repo (case-insensitive match)
                    valid_labels = []
                    invalid_labels = []
                    for label in all_labels:
                        label_lower = label.lower()
                        if label_lower in available_labels:
                            # Use the actual label name from the repo
                            valid_labels.append(available_labels[label_lower])
                        else:
                            invalid_labels.append(label)
                    
                    if invalid_labels:
                        click.echo(f"{Fore.YELLOW}Warning: Skipping labels not found in repo: {', '.join(invalid_labels)}{Style.RESET_ALL}")
                        click.echo(f"{Fore.YELLOW}Tip: Use --skip-labels to ignore label validation{Style.RESET_ALL}")
                    
                    for label in valid_labels:
                        gh_cmd.extend(["--label", label])
                else:
                    # Couldn't get labels, skip them
                    click.echo(f"{Fore.YELLOW}Warning: Couldn't verify labels, creating issue without them{Style.RESET_ALL}")
            elif skip_labels and all_labels:
                click.echo(f"{Fore.YELLOW}Skipping labels as requested: {', '.join(all_labels)}{Style.RESET_ALL}")
            
            # Add assignee
            if assignee:
                gh_cmd.extend(["--assignee", assignee])
            
            # Create the issue
            if debug:
                click.echo(f"{Fore.YELLOW}Debug - Running command: {' '.join(gh_cmd)}{Style.RESET_ALL}")
            
            result = subprocess.run(
                gh_cmd,
                capture_output=True,
                text=True,
                cwd=project_dir,
            )
            
            if result.returncode == 0:
                issue_url = result.stdout.strip()
                
                # gh issue create returns the URL on stdout
                if not issue_url or not issue_url.startswith('http'):
                    # If no URL returned, try to get the latest issue
                    click.echo(f"{Fore.YELLOW}Issue created but URL not captured. Fetching latest issue...{Style.RESET_ALL}")
                    
                    list_cmd = ["gh", "issue", "list", "--repo", target_issue_repo, "--limit", "1", "--json", "url,title"]
                    list_result = subprocess.run(list_cmd, capture_output=True, text=True, cwd=project_dir)
                    
                    if list_result.returncode == 0:
                        try:
                            issues = json.loads(list_result.stdout)
                            if issues:
                                issue_url = issues[0].get('url', '')
                        except:
                            pass
                
                click.echo(f"\n{Fore.GREEN}✓ Issue created successfully!{Style.RESET_ALL}")
                
                if issue_url and issue_url.startswith('http'):
                    click.echo(f"{Fore.CYAN}📎 Issue URL: {Fore.BLUE}{issue_url}{Style.RESET_ALL}")
                
                # Open in browser if requested
                if open_browser:
                    import webbrowser
                    click.echo(f"{Fore.YELLOW}Opening in browser...{Style.RESET_ALL}")
                    webbrowser.open(issue_url)
                else:
                    click.echo(f"\n{Fore.YELLOW}Tip: Use --open to automatically open in browser{Style.RESET_ALL}")
                
                # Also return the URL for potential scripting use
                return issue_url
            else:
                click.echo(f"{Fore.RED}✗ Failed to create issue: {result.stderr}{Style.RESET_ALL}")
                if "Unauthorized" in result.stderr or "auth" in result.stderr.lower():
                    click.echo(f"{Fore.YELLOW}Tip: Make sure you're authenticated with: gh auth login{Style.RESET_ALL}")
                if "not found" in result.stderr.lower():
                    click.echo(f"{Fore.YELLOW}Tip: Check that the repository {target_issue_repo} exists and you have access{Style.RESET_ALL}")
                sys.exit(1)
        else:
            click.echo(f"\n{Fore.YELLOW}Dry run - issue not created{Style.RESET_ALL}")
            
    except subprocess.TimeoutExpired:
        click.echo(f"{Fore.RED}✗ Claude analysis timed out after {timeout} seconds{Style.RESET_ALL}")
        click.echo(f"{Fore.YELLOW}Try using --quick mode or increase timeout with --timeout 300{Style.RESET_ALL}")
        sys.exit(1)
    except Exception as e:
        click.echo(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")
        sys.exit(1)


if __name__ == "__main__":
    main()