"""Video text extraction using Google Gen AI SDK and gsutil."""

import logging
import subprocess
import json
import os
import uuid
from pathlib import Path
from typing import Optional, Dict, Any
import tempfile

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)


class VideoTextExtractor:
    """Extract text from videos using Google Gen AI SDK."""
    
    def __init__(
        self,
        project_id: Optional[str] = None,
        location: str = "us-central1",
        model_name: str = "gemini-2.0-flash-001",
        bucket_name: Optional[str] = None,
    ):
        """Initialize the video text extractor.
        
        Args:
            project_id: Google Cloud project ID
            location: Vertex AI location
            model_name: Model to use for extraction
            bucket_name: GCS bucket for temporary storage
        """
        self.project_id = project_id or os.getenv("GOOGLE_PROJECT_ID")
        self.location = location
        self.model_name = model_name
        self.bucket_name = bucket_name
        
        if not self.project_id:
            self.project_id = self._get_gcloud_project()
        
        if self.project_id:
            # Initialize Google Gen AI client for Vertex AI
            self.client = genai.Client(
                vertexai=True,
                project=self.project_id,
                location=self.location
            )
        else:
            self.client = None
            logger.warning("No project ID found. Text extraction will not be available.")
    
    def _get_gcloud_project(self) -> Optional[str]:
        """Get the current gcloud project ID."""
        try:
            result = subprocess.run(
                ["gcloud", "config", "get-value", "project"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                project_id = result.stdout.strip()
                if project_id and project_id != "(unset)":
                    logger.info(f"Using gcloud project: {project_id}")
                    return project_id
        except Exception as e:
            logger.debug(f"Could not get gcloud project: {e}")
        return None
    
    def check_gsutil(self) -> bool:
        """Check if gsutil is available and authenticated."""
        try:
            result = subprocess.run(
                ["gsutil", "version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                logger.debug("gsutil is available")
                return True
        except FileNotFoundError:
            logger.error("gsutil not found. Please install Google Cloud SDK.")
        except Exception as e:
            logger.error(f"Error checking gsutil: {e}")
        return False
    
    def _upload_to_gcs(self, local_path: Path, bucket_name: str) -> str:
        """Upload a file to GCS using gsutil.
        
        Args:
            local_path: Path to local file
            bucket_name: GCS bucket name
            
        Returns:
            GCS URI of uploaded file
        """
        unique_id = uuid.uuid4().hex[:8]
        filename = f"temp-video-extraction/{unique_id}_{local_path.name}"
        gcs_path = f"gs://{bucket_name}/{filename}"
        
        logger.info(f"Uploading {local_path.name} to {gcs_path}")
        
        try:
            result = subprocess.run(
                ["gsutil", "cp", str(local_path), gcs_path],
                capture_output=True,
                text=True,
                timeout=300,  # 5 minutes timeout for upload
            )
            
            if result.returncode == 0:
                logger.info(f"Successfully uploaded to {gcs_path}")
                return gcs_path
            else:
                logger.error(f"Upload failed: {result.stderr}")
                raise Exception(f"Failed to upload to GCS: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            logger.error("Upload timed out")
            raise Exception("Upload to GCS timed out")
        except Exception as e:
            logger.error(f"Upload error: {e}")
            raise
    
    def _cleanup_gcs(self, gcs_path: str) -> None:
        """Remove temporary file from GCS.
        
        Args:
            gcs_path: GCS URI to remove
        """
        try:
            logger.debug(f"Cleaning up {gcs_path}")
            subprocess.run(
                ["gsutil", "rm", gcs_path],
                capture_output=True,
                text=True,
                timeout=30,
            )
            logger.debug(f"Cleaned up {gcs_path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup {gcs_path}: {e}")
    
    def extract_text(
        self,
        video_path: str,
        bucket_name: Optional[str] = None,
        prompt: Optional[str] = None,
        cleanup: bool = True,
    ) -> Dict[str, Any]:
        """Extract text from a video file.
        
        Args:
            video_path: Path to video file
            bucket_name: GCS bucket for temporary storage
            prompt: Custom prompt for extraction
            cleanup: Whether to cleanup GCS file after extraction
            
        Returns:
            Dictionary with extracted text and metadata
        """
        if not self.client:
            raise Exception("Google Gen AI client not initialized. Please set project ID.")
        
        if not self.check_gsutil():
            raise Exception("gsutil not available or not authenticated")
        
        bucket = bucket_name or self.bucket_name
        if not bucket:
            raise Exception("No bucket specified for temporary storage")
        
        video_path = Path(video_path)
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        if prompt is None:
            prompt = (
                "Provide a detailed description of this video. "
                "Include:\n"
                "1. Everything that people say (transcribe all speech)\n"
                "2. Important visual elements and actions\n"
                "3. Any text that appears on screen\n"
                "4. The overall context and purpose of the video\n"
                "Format the response clearly with sections."
            )
        
        gcs_path = None
        try:
            # Upload to GCS
            gcs_path = self._upload_to_gcs(video_path, bucket)
            
            # Determine MIME type
            mime_type = self._get_mime_type(video_path)
            
            # Create video part for Google Gen AI
            video_part = types.Part.from_uri(
                file_uri=gcs_path,
                mime_type=mime_type
            )
            
            # Generate content
            logger.info(f"Extracting text from {video_path.name}")
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=[prompt, video_part]
            )
            
            # Prepare result
            result = {
                "video_file": str(video_path),
                "video_name": video_path.name,
                "prompt": prompt,
                "extracted_text": response.text,
                "model": self.model_name,
                "project_id": self.project_id,
            }
            
            logger.info(f"Successfully extracted text from {video_path.name}")
            return result
            
        except Exception as e:
            logger.error(f"Text extraction failed: {e}")
            
            # Provide helpful error messages
            error_msg = str(e)
            if "Service agents are being provisioned" in error_msg:
                raise Exception(
                    "Service agents are being provisioned. This happens when first using Vertex AI.\n"
                    "Please wait 2-3 minutes and try again."
                )
            elif "Publisher Model" in error_msg and "was not found" in error_msg:
                raise Exception(
                    f"Model '{self.model_name}' not available in your project.\n"
                    "Try using 'gemini-2.0-flash-001' or 'gemini-1.5-pro-001'.\n"
                    "Check available models at: https://cloud.google.com/vertex-ai/docs/generative-ai/model-reference/gemini"
                )
            elif "403" in error_msg or "permission" in error_msg.lower():
                raise Exception(
                    "Permission denied. Please check:\n"
                    "1. Vertex AI API is enabled: gcloud services enable aiplatform.googleapis.com\n"
                    "2. You have the right permissions for the project\n"
                    "3. You're authenticated: gcloud auth application-default login"
                )
            elif "bucket" in error_msg.lower():
                raise Exception(
                    f"Bucket access error for '{bucket}'.\n"
                    "Please check:\n"
                    "1. Bucket exists: gsutil ls gs://{bucket}\n"
                    "2. You have write permissions: gsutil acl get gs://{bucket}\n"
                    "3. Bucket name is correct in VIDEO_TASKER_BUCKET env var or --bucket flag"
                )
            else:
                raise
        finally:
            if cleanup and gcs_path:
                self._cleanup_gcs(gcs_path)
    
    def _get_mime_type(self, file_path: Path) -> str:
        """Get MIME type based on file extension.
        
        Args:
            file_path: Path to file
            
        Returns:
            MIME type string
        """
        extension = file_path.suffix.lower()
        mime_types = {
            ".mp4": "video/mp4",
            ".mov": "video/quicktime",
            ".mkv": "video/x-matroska",
            ".avi": "video/x-msvideo",
            ".webm": "video/webm",
        }
        return mime_types.get(extension, "video/mp4")
    
    def extract_batch(
        self,
        video_paths: list,
        bucket_name: Optional[str] = None,
        prompt: Optional[str] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """Extract text from multiple videos.
        
        Args:
            video_paths: List of video file paths
            bucket_name: GCS bucket for temporary storage
            prompt: Custom prompt for extraction
            
        Returns:
            Dictionary mapping file paths to extraction results
        """
        results = {}
        
        for video_path in video_paths:
            try:
                result = self.extract_text(video_path, bucket_name, prompt)
                results[str(video_path)] = result
            except Exception as e:
                logger.error(f"Failed to extract from {video_path}: {e}")
                results[str(video_path)] = {
                    "error": str(e),
                    "video_file": str(video_path),
                }
        
        return results
    
    def save_extraction(
        self,
        result: Dict[str, Any],
        output_dir: str = "output/transcripts",
        format: str = "txt",
    ) -> Path:
        """Save extraction result to file.
        
        Args:
            result: Extraction result dictionary
            output_dir: Directory to save output
            format: Output format (txt or json)
            
        Returns:
            Path to saved file
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        video_name = Path(result["video_name"]).stem
        
        if format == "json":
            output_file = output_dir / f"{video_name}.json"
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
        else:  # txt format
            output_file = output_dir / f"{video_name}.txt"
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(f"Video: {result['video_name']}\n")
                f.write(f"{'=' * 50}\n\n")
                f.write(result["extracted_text"])
        
        logger.info(f"Saved extraction to {output_file}")
        return output_file