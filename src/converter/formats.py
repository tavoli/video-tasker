"""Format handling utilities and codec presets."""

from typing import Dict, Any, List

SUPPORTED_INPUT_FORMATS: List[str] = ["mov", "mkv"]
OUTPUT_FORMAT: str = "mp4"

CODEC_PRESETS: Dict[str, Dict[str, Any]] = {
    "high": {
        "video_codec": "libx264",
        "audio_codec": "aac",
        "video_bitrate": "8M",
        "audio_bitrate": "320k",
        "crf": 18,
        "preset": "slow",
        "description": "High quality output with larger file size",
    },
    "balanced": {
        "video_codec": "libx264",
        "audio_codec": "aac",
        "video_bitrate": "4M",
        "audio_bitrate": "192k",
        "crf": 23,
        "preset": "medium",
        "description": "Balanced quality and file size",
    },
    "web": {
        "video_codec": "libx264",
        "audio_codec": "aac",
        "video_bitrate": "2M",
        "audio_bitrate": "128k",
        "crf": 28,
        "preset": "fast",
        "scale": "1280",
        "description": "Optimized for web streaming",
    },
    "mobile": {
        "video_codec": "libx264",
        "audio_codec": "aac",
        "video_bitrate": "1M",
        "audio_bitrate": "96k",
        "crf": 30,
        "preset": "fast",
        "scale": "854",
        "description": "Optimized for mobile devices",
    },
}

VIDEO_EXTENSIONS: Dict[str, List[str]] = {
    "mov": ["mov", "MOV"],
    "mkv": ["mkv", "MKV", "matroska"],
    "mp4": ["mp4", "MP4", "m4v", "M4V"],
}


def get_format_from_extension(file_path: str) -> str:
    """Get the video format from file extension.
    
    Args:
        file_path: Path to the video file
        
    Returns:
        Video format string or empty string if not recognized
    """
    extension = file_path.split(".")[-1].lower()
    
    for format_name, extensions in VIDEO_EXTENSIONS.items():
        if extension in [ext.lower() for ext in extensions]:
            return format_name
    
    return ""


def is_supported_input_format(file_path: str) -> bool:
    """Check if the file has a supported input format.
    
    Args:
        file_path: Path to the video file
        
    Returns:
        True if format is supported, False otherwise
    """
    format_name = get_format_from_extension(file_path)
    return format_name in SUPPORTED_INPUT_FORMATS


def get_preset_description(preset_name: str) -> str:
    """Get a description for a codec preset.
    
    Args:
        preset_name: Name of the preset
        
    Returns:
        Description string or empty string if preset not found
    """
    preset = CODEC_PRESETS.get(preset_name, {})
    return preset.get("description", "")


def list_available_presets() -> List[Dict[str, str]]:
    """List all available codec presets.
    
    Returns:
        List of preset information dictionaries
    """
    presets = []
    for name, settings in CODEC_PRESETS.items():
        presets.append({
            "name": name,
            "description": settings.get("description", ""),
            "video_codec": settings.get("video_codec", ""),
            "video_bitrate": settings.get("video_bitrate", ""),
            "crf": str(settings.get("crf", "")),
        })
    return presets