import os
import uuid
import aiofiles
from fastapi import UploadFile
import subprocess
import json
from app.core.config import settings


class VideoService:
    """Service for handling video upload and processing"""

    @staticmethod
    async def save_uploaded_video(file: UploadFile, project_id: int) -> dict:
        """Save uploaded video file and extract metadata"""
        # Generate unique filename
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{project_id}_{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)

        # Save file
        async with aiofiles.open(file_path, 'wb') as out_file:
            content = await file.read()
            await out_file.write(content)

        # Get file size
        file_size = os.path.getsize(file_path)

        # Extract video metadata using ffprobe
        metadata = await VideoService.get_video_metadata(file_path)

        return {
            "filename": file.filename,
            "storage_path": file_path,
            "file_size": file_size,
            "duration": metadata.get("duration"),
            "resolution": metadata.get("resolution"),
            "audio_track_count": metadata.get("audio_tracks", 1)
        }

    @staticmethod
    async def get_video_metadata(file_path: str) -> dict:
        """Extract video metadata using ffprobe"""
        try:
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                file_path
            ]

            result = subprocess.run(cmd, capture_output=True, text=True)
            data = json.loads(result.stdout)

            duration = float(data.get('format', {}).get('duration', 0))

            # Find video stream for resolution
            resolution = None
            audio_tracks = 0

            for stream in data.get('streams', []):
                if stream.get('codec_type') == 'video' and not resolution:
                    width = stream.get('width', 0)
                    height = stream.get('height', 0)
                    resolution = f"{width}x{height}"
                elif stream.get('codec_type') == 'audio':
                    audio_tracks += 1

            return {
                "duration": duration,
                "resolution": resolution,
                "audio_tracks": audio_tracks
            }
        except Exception as e:
            print(f"Error extracting metadata: {e}")
            return {}

    @staticmethod
    async def extract_audio(video_path: str, output_path: str = None) -> str:
        """Extract audio from video file for transcription"""
        if not output_path:
            base_name = os.path.splitext(video_path)[0]
            output_path = f"{base_name}.wav"

        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-vn',
            '-acodec', 'pcm_s16le',
            '-ar', '16000',
            '-ac', '1',
            '-y',
            output_path
        ]

        subprocess.run(cmd, capture_output=True)
        return output_path

    @staticmethod
    async def delete_video(file_path: str):
        """Delete video file from storage"""
        if os.path.exists(file_path):
            os.remove(file_path)

    @staticmethod
    async def get_video_duration(file_path: str) -> float:
        """Get video duration in seconds"""
        metadata = await VideoService.get_video_metadata(file_path)
        return metadata.get("duration", 0)
