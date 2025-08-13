"""Core video conversion functionality using ffmpeg-python."""

import logging
import os
from pathlib import Path
from typing import Optional, Dict, Any, List
import ffmpeg
from tqdm import tqdm
import subprocess
import json

from .formats import SUPPORTED_INPUT_FORMATS, OUTPUT_FORMAT, CODEC_PRESETS
from .validators import validate_input_file, validate_output_path

logger = logging.getLogger(__name__)


class VideoConverter:
    """Handles video conversion from MOV/MKV to MP4."""

    def __init__(
        self,
        input_dir: str = "data",
        output_dir: str = "output",
        preset: str = "balanced",
        overwrite: bool = False,
    ):
        """Initialize the video converter.
        
        Args:
            input_dir: Directory containing input video files
            output_dir: Directory for converted video files
            preset: Quality preset (high, balanced, web, mobile)
            overwrite: Whether to overwrite existing output files
        """
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.preset = preset
        self.overwrite = overwrite
        self.codec_settings = CODEC_PRESETS.get(preset, CODEC_PRESETS["balanced"])
        
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def get_video_info(self, input_path: Path) -> Dict[str, Any]:
        """Get video file information using ffprobe.
        
        Args:
            input_path: Path to the input video file
            
        Returns:
            Dictionary containing video metadata
        """
        try:
            probe = ffmpeg.probe(str(input_path))
            video_info = next(
                (stream for stream in probe["streams"] if stream["codec_type"] == "video"),
                None,
            )
            if video_info:
                return {
                    "duration": float(probe["format"].get("duration", 0)),
                    "width": video_info.get("width"),
                    "height": video_info.get("height"),
                    "codec": video_info.get("codec_name"),
                    "bitrate": probe["format"].get("bit_rate"),
                    "size": int(probe["format"].get("size", 0)),
                }
            return {}
        except ffmpeg.Error as e:
            logger.error(f"Error getting video info for {input_path}: {e}")
            return {}

    def convert_single(
        self,
        input_file: str,
        output_file: Optional[str] = None,
        custom_settings: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Convert a single video file to MP4.
        
        Args:
            input_file: Path to the input video file
            output_file: Optional custom output file path
            custom_settings: Optional custom codec settings
            
        Returns:
            True if conversion successful, False otherwise
        """
        input_path = Path(input_file)
        
        if not validate_input_file(input_path):
            return False
        
        if output_file:
            output_path = Path(output_file)
        else:
            output_path = self.output_dir / f"{input_path.stem}.mp4"
        
        if not validate_output_path(output_path, self.overwrite):
            return False
        
        settings = custom_settings or self.codec_settings
        
        logger.info(f"Converting {input_path} to {output_path}")
        logger.info(f"Using preset: {self.preset}, settings: {settings}")
        
        try:
            video_info = self.get_video_info(input_path)
            total_duration = video_info.get("duration", 0)
            
            input_stream = ffmpeg.input(str(input_path))
            
            output_args = {
                "vcodec": settings["video_codec"],
                "acodec": settings["audio_codec"],
                "video_bitrate": settings["video_bitrate"],
                "audio_bitrate": settings["audio_bitrate"],
            }
            
            if settings.get("crf"):
                output_args["crf"] = settings["crf"]
            
            if settings.get("scale"):
                scale = settings["scale"]
                output_args["vf"] = f"scale={scale}:-1"
            
            output_stream = ffmpeg.output(
                input_stream,
                str(output_path),
                **output_args
            )
            
            if self.overwrite:
                output_stream = output_stream.overwrite_output()
            
            cmd = output_stream.compile()
            logger.debug(f"FFmpeg command: {' '.join(cmd)}")
            
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
            )
            
            with tqdm(
                total=100,
                desc=f"Converting {input_path.name}",
                unit="%",
                ncols=100,
            ) as pbar:
                for line in process.stderr:
                    if "time=" in line:
                        time_str = line.split("time=")[1].split()[0]
                        try:
                            time_parts = time_str.split(":")
                            current_time = (
                                float(time_parts[0]) * 3600
                                + float(time_parts[1]) * 60
                                + float(time_parts[2])
                            )
                            if total_duration > 0:
                                progress = (current_time / total_duration) * 100
                                pbar.update(progress - pbar.n)
                        except (ValueError, IndexError):
                            pass
            
            process.wait()
            
            if process.returncode == 0:
                output_info = self.get_video_info(output_path)
                logger.info(
                    f"Conversion successful! Output: {output_path} "
                    f"(Size: {output_info.get('size', 0) / 1024 / 1024:.2f} MB)"
                )
                return True
            else:
                logger.error(f"Conversion failed with return code {process.returncode}")
                return False
                
        except Exception as e:
            logger.error(f"Error converting {input_path}: {e}")
            return False

    def convert_batch(
        self,
        input_pattern: Optional[str] = None,
        custom_settings: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, bool]:
        """Convert multiple video files in batch.
        
        Args:
            input_pattern: Optional file pattern (e.g., "*.mov")
            custom_settings: Optional custom codec settings
            
        Returns:
            Dictionary mapping file paths to conversion success status
        """
        results = {}
        
        if input_pattern:
            video_files = list(self.input_dir.glob(input_pattern))
        else:
            video_files = []
            for ext in SUPPORTED_INPUT_FORMATS:
                video_files.extend(self.input_dir.glob(f"*.{ext}"))
                video_files.extend(self.input_dir.glob(f"*.{ext.upper()}"))
        
        if not video_files:
            logger.warning(f"No video files found in {self.input_dir}")
            return results
        
        logger.info(f"Found {len(video_files)} video files to convert")
        
        for video_file in video_files:
            success = self.convert_single(str(video_file), custom_settings=custom_settings)
            results[str(video_file)] = success
        
        successful = sum(1 for success in results.values() if success)
        logger.info(f"Batch conversion complete: {successful}/{len(results)} successful")
        
        return results

    def list_available_files(self) -> List[Dict[str, Any]]:
        """List all available video files for conversion.
        
        Returns:
            List of dictionaries containing file information
        """
        files = []
        
        for ext in SUPPORTED_INPUT_FORMATS:
            for video_file in self.input_dir.glob(f"*.{ext}"):
                info = self.get_video_info(video_file)
                files.append({
                    "path": str(video_file),
                    "name": video_file.name,
                    "size_mb": info.get("size", 0) / 1024 / 1024,
                    "duration_seconds": info.get("duration", 0),
                    "resolution": f"{info.get('width', 'N/A')}x{info.get('height', 'N/A')}",
                    "codec": info.get("codec", "unknown"),
                })
            
            for video_file in self.input_dir.glob(f"*.{ext.upper()}"):
                info = self.get_video_info(video_file)
                files.append({
                    "path": str(video_file),
                    "name": video_file.name,
                    "size_mb": info.get("size", 0) / 1024 / 1024,
                    "duration_seconds": info.get("duration", 0),
                    "resolution": f"{info.get('width', 'N/A')}x{info.get('height', 'N/A')}",
                    "codec": info.get("codec", "unknown"),
                })
        
        return files