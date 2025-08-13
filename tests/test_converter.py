"""Unit tests for the video converter module."""

import unittest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import tempfile
import shutil

from src.converter import VideoConverter
from src.converter.formats import (
    get_format_from_extension,
    is_supported_input_format,
    get_preset_description,
)


class TestVideoConverter(unittest.TestCase):
    """Test cases for VideoConverter class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.input_dir = Path(self.temp_dir) / "input"
        self.output_dir = Path(self.temp_dir) / "output"
        self.input_dir.mkdir()
        self.output_dir.mkdir()
        
        self.converter = VideoConverter(
            input_dir=str(self.input_dir),
            output_dir=str(self.output_dir),
        )
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir)
    
    @patch("src.converter.video_converter.ffmpeg.probe")
    def test_get_video_info(self, mock_probe):
        """Test getting video information."""
        mock_probe.return_value = {
            "format": {
                "duration": "120.5",
                "bit_rate": "5000000",
                "size": "75000000",
            },
            "streams": [
                {
                    "codec_type": "video",
                    "width": 1920,
                    "height": 1080,
                    "codec_name": "h264",
                }
            ],
        }
        
        test_file = self.input_dir / "test.mov"
        test_file.touch()
        
        info = self.converter.get_video_info(test_file)
        
        self.assertEqual(info["duration"], 120.5)
        self.assertEqual(info["width"], 1920)
        self.assertEqual(info["height"], 1080)
        self.assertEqual(info["codec"], "h264")
    
    @patch("src.converter.video_converter.subprocess.Popen")
    @patch("src.converter.video_converter.ffmpeg.probe")
    def test_convert_single_success(self, mock_probe, mock_popen):
        """Test successful single file conversion."""
        mock_probe.return_value = {
            "format": {"duration": "60.0"},
            "streams": [{"codec_type": "video"}],
        }
        
        mock_process = MagicMock()
        mock_process.returncode = 0
        mock_process.stderr = iter([])
        mock_popen.return_value = mock_process
        
        test_file = self.input_dir / "test.mov"
        test_file.touch()
        
        result = self.converter.convert_single(str(test_file))
        
        self.assertTrue(result)
    
    def test_list_available_files_empty(self):
        """Test listing files when directory is empty."""
        files = self.converter.list_available_files()
        self.assertEqual(len(files), 0)
    
    @patch("src.converter.video_converter.ffmpeg.probe")
    def test_list_available_files_with_videos(self, mock_probe):
        """Test listing files with video files present."""
        mock_probe.return_value = {
            "format": {
                "duration": "120.0",
                "size": "50000000",
            },
            "streams": [
                {
                    "codec_type": "video",
                    "width": 1920,
                    "height": 1080,
                    "codec_name": "h264",
                }
            ],
        }
        
        (self.input_dir / "video1.mov").touch()
        (self.input_dir / "video2.mkv").touch()
        (self.input_dir / "not_video.txt").touch()
        
        files = self.converter.list_available_files()
        
        self.assertEqual(len(files), 2)
        file_names = [f["name"] for f in files]
        self.assertIn("video1.mov", file_names)
        self.assertIn("video2.mkv", file_names)


class TestFormatUtilities(unittest.TestCase):
    """Test cases for format handling utilities."""
    
    def test_get_format_from_extension(self):
        """Test format detection from file extension."""
        self.assertEqual(get_format_from_extension("video.mov"), "mov")
        self.assertEqual(get_format_from_extension("video.MOV"), "mov")
        self.assertEqual(get_format_from_extension("video.mkv"), "mkv")
        self.assertEqual(get_format_from_extension("video.MKV"), "mkv")
        self.assertEqual(get_format_from_extension("video.mp4"), "mp4")
        self.assertEqual(get_format_from_extension("video.txt"), "")
    
    def test_is_supported_input_format(self):
        """Test checking if format is supported."""
        self.assertTrue(is_supported_input_format("video.mov"))
        self.assertTrue(is_supported_input_format("video.MOV"))
        self.assertTrue(is_supported_input_format("video.mkv"))
        self.assertTrue(is_supported_input_format("video.MKV"))
        self.assertFalse(is_supported_input_format("video.mp4"))
        self.assertFalse(is_supported_input_format("video.avi"))
    
    def test_get_preset_description(self):
        """Test getting preset descriptions."""
        self.assertIn("High quality", get_preset_description("high"))
        self.assertIn("Balanced", get_preset_description("balanced"))
        self.assertIn("web", get_preset_description("web"))
        self.assertIn("mobile", get_preset_description("mobile"))
        self.assertEqual(get_preset_description("invalid"), "")


if __name__ == "__main__":
    unittest.main()