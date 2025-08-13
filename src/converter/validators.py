"""Input validation utilities."""

import logging
from pathlib import Path
from typing import Optional

from .formats import is_supported_input_format

logger = logging.getLogger(__name__)


def validate_input_file(file_path: Path) -> bool:
    """Validate input video file.
    
    Args:
        file_path: Path to the input video file
        
    Returns:
        True if file is valid, False otherwise
    """
    if not file_path.exists():
        logger.error(f"Input file not found: {file_path}")
        return False
    
    if not file_path.is_file():
        logger.error(f"Input path is not a file: {file_path}")
        return False
    
    if not is_supported_input_format(str(file_path)):
        logger.error(
            f"Unsupported input format: {file_path.suffix}. "
            f"Supported formats: MOV, MKV"
        )
        return False
    
    if file_path.stat().st_size == 0:
        logger.error(f"Input file is empty: {file_path}")
        return False
    
    return True


def validate_output_path(output_path: Path, overwrite: bool = False) -> bool:
    """Validate output file path.
    
    Args:
        output_path: Path for the output video file
        overwrite: Whether to allow overwriting existing files
        
    Returns:
        True if output path is valid, False otherwise
    """
    if output_path.exists() and not overwrite:
        logger.error(
            f"Output file already exists: {output_path}. "
            f"Use --overwrite to replace it."
        )
        return False
    
    output_dir = output_path.parent
    if not output_dir.exists():
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created output directory: {output_dir}")
        except Exception as e:
            logger.error(f"Failed to create output directory {output_dir}: {e}")
            return False
    
    if not output_path.suffix.lower() == ".mp4":
        logger.warning(
            f"Output file extension is not .mp4: {output_path.suffix}. "
            f"Will be saved as MP4 format anyway."
        )
    
    return True


def validate_preset(preset: str, available_presets: list) -> bool:
    """Validate codec preset name.
    
    Args:
        preset: Name of the preset to validate
        available_presets: List of available preset names
        
    Returns:
        True if preset is valid, False otherwise
    """
    if preset not in available_presets:
        logger.error(
            f"Invalid preset: {preset}. "
            f"Available presets: {', '.join(available_presets)}"
        )
        return False
    
    return True


def validate_directory(dir_path: Path, create_if_missing: bool = False) -> bool:
    """Validate a directory path.
    
    Args:
        dir_path: Path to the directory
        create_if_missing: Whether to create directory if it doesn't exist
        
    Returns:
        True if directory is valid or created, False otherwise
    """
    if dir_path.exists():
        if not dir_path.is_dir():
            logger.error(f"Path exists but is not a directory: {dir_path}")
            return False
        return True
    
    if create_if_missing:
        try:
            dir_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created directory: {dir_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to create directory {dir_path}: {e}")
            return False
    else:
        logger.error(f"Directory does not exist: {dir_path}")
        return False


def validate_ffmpeg_installation() -> bool:
    """Check if FFmpeg is installed and accessible.
    
    Returns:
        True if FFmpeg is available, False otherwise
    """
    import subprocess
    
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            logger.debug("FFmpeg is installed and accessible")
            return True
        else:
            logger.error("FFmpeg returned non-zero exit code")
            return False
    except subprocess.TimeoutExpired:
        logger.error("FFmpeg check timed out")
        return False
    except FileNotFoundError:
        logger.error(
            "FFmpeg not found. Please install FFmpeg: "
            "https://ffmpeg.org/download.html"
        )
        return False
    except Exception as e:
        logger.error(f"Error checking FFmpeg installation: {e}")
        return False