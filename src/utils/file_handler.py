"""File handling utilities."""

import shutil
from pathlib import Path
from typing import List, Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class FileHandler:
    """Utility class for file operations."""
    
    @staticmethod
    def ensure_directory(path: Path) -> bool:
        """Ensure a directory exists, create if necessary.
        
        Args:
            path: Directory path
            
        Returns:
            True if directory exists or was created successfully
        """
        try:
            path.mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"Failed to create directory {path}: {e}")
            return False
    
    @staticmethod
    def get_file_size_mb(file_path: Path) -> float:
        """Get file size in megabytes.
        
        Args:
            file_path: Path to the file
            
        Returns:
            File size in MB or 0 if error
        """
        try:
            return file_path.stat().st_size / (1024 * 1024)
        except Exception as e:
            logger.error(f"Failed to get file size for {file_path}: {e}")
            return 0.0
    
    @staticmethod
    def copy_file(source: Path, destination: Path, overwrite: bool = False) -> bool:
        """Copy a file from source to destination.
        
        Args:
            source: Source file path
            destination: Destination file path
            overwrite: Whether to overwrite existing file
            
        Returns:
            True if copy successful, False otherwise
        """
        if not source.exists():
            logger.error(f"Source file does not exist: {source}")
            return False
        
        if destination.exists() and not overwrite:
            logger.error(f"Destination file already exists: {destination}")
            return False
        
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
            logger.info(f"Copied {source} to {destination}")
            return True
        except Exception as e:
            logger.error(f"Failed to copy file: {e}")
            return False
    
    @staticmethod
    def move_file(source: Path, destination: Path, overwrite: bool = False) -> bool:
        """Move a file from source to destination.
        
        Args:
            source: Source file path
            destination: Destination file path
            overwrite: Whether to overwrite existing file
            
        Returns:
            True if move successful, False otherwise
        """
        if not source.exists():
            logger.error(f"Source file does not exist: {source}")
            return False
        
        if destination.exists() and not overwrite:
            logger.error(f"Destination file already exists: {destination}")
            return False
        
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(destination))
            logger.info(f"Moved {source} to {destination}")
            return True
        except Exception as e:
            logger.error(f"Failed to move file: {e}")
            return False
    
    @staticmethod
    def delete_file(file_path: Path) -> bool:
        """Delete a file.
        
        Args:
            file_path: Path to the file to delete
            
        Returns:
            True if deletion successful, False otherwise
        """
        if not file_path.exists():
            logger.warning(f"File does not exist: {file_path}")
            return True
        
        try:
            file_path.unlink()
            logger.info(f"Deleted file: {file_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete file {file_path}: {e}")
            return False
    
    @staticmethod
    def list_files(
        directory: Path,
        pattern: str = "*",
        recursive: bool = False
    ) -> List[Path]:
        """List files in a directory matching a pattern.
        
        Args:
            directory: Directory to search
            pattern: File pattern (e.g., "*.mp4")
            recursive: Whether to search recursively
            
        Returns:
            List of matching file paths
        """
        if not directory.exists():
            logger.error(f"Directory does not exist: {directory}")
            return []
        
        try:
            if recursive:
                return list(directory.rglob(pattern))
            else:
                return list(directory.glob(pattern))
        except Exception as e:
            logger.error(f"Failed to list files in {directory}: {e}")
            return []
    
    @staticmethod
    def get_directory_info(directory: Path) -> Dict[str, Any]:
        """Get information about a directory.
        
        Args:
            directory: Directory path
            
        Returns:
            Dictionary with directory information
        """
        if not directory.exists():
            return {"exists": False}
        
        try:
            files = list(directory.iterdir())
            total_size = sum(f.stat().st_size for f in files if f.is_file())
            
            return {
                "exists": True,
                "path": str(directory),
                "file_count": sum(1 for f in files if f.is_file()),
                "dir_count": sum(1 for d in files if d.is_dir()),
                "total_size_mb": total_size / (1024 * 1024),
            }
        except Exception as e:
            logger.error(f"Failed to get directory info for {directory}: {e}")
            return {"exists": True, "error": str(e)}