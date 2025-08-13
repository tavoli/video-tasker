"""Unit tests for validation utilities."""

import unittest
from pathlib import Path
import tempfile
import shutil
from unittest.mock import patch, MagicMock

from src.converter.validators import (
    validate_input_file,
    validate_output_path,
    validate_preset,
    validate_directory,
    validate_ffmpeg_installation,
)


class TestValidators(unittest.TestCase):
    """Test cases for validation functions."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir)
    
    def test_validate_input_file_exists(self):
        """Test validation of existing input file."""
        test_file = self.test_dir / "test.mov"
        test_file.write_text("dummy content")
        
        self.assertTrue(validate_input_file(test_file))
    
    def test_validate_input_file_not_exists(self):
        """Test validation of non-existent input file."""
        test_file = self.test_dir / "nonexistent.mov"
        
        self.assertFalse(validate_input_file(test_file))
    
    def test_validate_input_file_wrong_format(self):
        """Test validation of unsupported format."""
        test_file = self.test_dir / "test.avi"
        test_file.write_text("dummy content")
        
        self.assertFalse(validate_input_file(test_file))
    
    def test_validate_input_file_empty(self):
        """Test validation of empty file."""
        test_file = self.test_dir / "empty.mov"
        test_file.touch()
        
        self.assertFalse(validate_input_file(test_file))
    
    def test_validate_output_path_new_file(self):
        """Test validation of new output path."""
        output_file = self.test_dir / "output.mp4"
        
        self.assertTrue(validate_output_path(output_file))
    
    def test_validate_output_path_exists_no_overwrite(self):
        """Test validation when output exists and overwrite is False."""
        output_file = self.test_dir / "output.mp4"
        output_file.touch()
        
        self.assertFalse(validate_output_path(output_file, overwrite=False))
    
    def test_validate_output_path_exists_with_overwrite(self):
        """Test validation when output exists and overwrite is True."""
        output_file = self.test_dir / "output.mp4"
        output_file.touch()
        
        self.assertTrue(validate_output_path(output_file, overwrite=True))
    
    def test_validate_output_path_creates_directory(self):
        """Test that output directory is created if missing."""
        output_file = self.test_dir / "new_dir" / "output.mp4"
        
        result = validate_output_path(output_file)
        
        self.assertTrue(result)
        self.assertTrue(output_file.parent.exists())
    
    def test_validate_preset_valid(self):
        """Test validation of valid preset."""
        presets = ["high", "balanced", "web", "mobile"]
        
        self.assertTrue(validate_preset("high", presets))
        self.assertTrue(validate_preset("balanced", presets))
    
    def test_validate_preset_invalid(self):
        """Test validation of invalid preset."""
        presets = ["high", "balanced", "web", "mobile"]
        
        self.assertFalse(validate_preset("ultra", presets))
        self.assertFalse(validate_preset("", presets))
    
    def test_validate_directory_exists(self):
        """Test validation of existing directory."""
        self.assertTrue(validate_directory(self.test_dir))
    
    def test_validate_directory_not_exists_no_create(self):
        """Test validation of non-existent directory without creation."""
        new_dir = self.test_dir / "nonexistent"
        
        self.assertFalse(validate_directory(new_dir, create_if_missing=False))
    
    def test_validate_directory_not_exists_with_create(self):
        """Test validation of non-existent directory with creation."""
        new_dir = self.test_dir / "new_directory"
        
        result = validate_directory(new_dir, create_if_missing=True)
        
        self.assertTrue(result)
        self.assertTrue(new_dir.exists())
    
    def test_validate_directory_file_not_dir(self):
        """Test validation when path is a file, not directory."""
        file_path = self.test_dir / "file.txt"
        file_path.touch()
        
        self.assertFalse(validate_directory(file_path))
    
    @patch("subprocess.run")
    def test_validate_ffmpeg_installation_success(self, mock_run):
        """Test successful FFmpeg validation."""
        mock_run.return_value = MagicMock(returncode=0)
        
        self.assertTrue(validate_ffmpeg_installation())
    
    @patch("subprocess.run")
    def test_validate_ffmpeg_installation_not_found(self, mock_run):
        """Test FFmpeg validation when not installed."""
        mock_run.side_effect = FileNotFoundError()
        
        self.assertFalse(validate_ffmpeg_installation())
    
    @patch("subprocess.run")
    def test_validate_ffmpeg_installation_error(self, mock_run):
        """Test FFmpeg validation with error."""
        mock_run.return_value = MagicMock(returncode=1)
        
        self.assertFalse(validate_ffmpeg_installation())


if __name__ == "__main__":
    unittest.main()