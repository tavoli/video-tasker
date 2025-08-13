"""Command-line interface for the video converter."""

import sys
import os
from pathlib import Path
from typing import Optional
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


@main.command()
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
def list(input_dir: str, detailed: bool) -> None:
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


if __name__ == "__main__":
    main()