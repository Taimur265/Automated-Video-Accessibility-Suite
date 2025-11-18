import os
from typing import List, Dict, Any, Optional
from gtts import gTTS
from pydub import AudioSegment
from app.core.config import settings


class AudioDescriptionService:
    """Service for generating audio descriptions for videos"""

    # Available voice configurations
    VOICE_OPTIONS = {
        "en": {"lang": "en", "tld": "com"},
        "en-uk": {"lang": "en", "tld": "co.uk"},
        "en-au": {"lang": "en", "tld": "com.au"},
        "es": {"lang": "es", "tld": "es"},
        "fr": {"lang": "fr", "tld": "fr"},
        "de": {"lang": "de", "tld": "de"},
    }

    @staticmethod
    async def generate_description_script(
        video_analysis: Dict[str, Any],
        dialogue_gaps: List[Dict]
    ) -> List[Dict]:
        """
        Generate audio description script based on video analysis

        Args:
            video_analysis: Scene analysis with visual content descriptions
            dialogue_gaps: List of time gaps between dialogue

        Returns:
            List of description segments with text and timing
        """
        descriptions = []

        # This is a placeholder - real implementation would use
        # computer vision models to analyze video content

        for gap in dialogue_gaps:
            # Check if there's visual content to describe in this gap
            start_time = gap["start"]
            end_time = gap["end"]
            duration = end_time - start_time

            # Only add descriptions if gap is long enough (> 2 seconds)
            if duration >= 2.0:
                # Find relevant visual content for this time
                relevant_content = AudioDescriptionService._find_visual_content(
                    video_analysis, start_time, end_time
                )

                if relevant_content:
                    descriptions.append({
                        "text": relevant_content,
                        "start_time": start_time,
                        "end_time": end_time,
                        "duration": duration
                    })

        return descriptions

    @staticmethod
    def _find_visual_content(
        analysis: Dict[str, Any],
        start: float,
        end: float
    ) -> Optional[str]:
        """Find visual content description for a time range"""
        # Placeholder - would query scene analysis results
        scenes = analysis.get("scenes", [])

        for scene in scenes:
            if scene["start"] <= start and scene["end"] >= end:
                return scene.get("description", "")

        return None

    @staticmethod
    async def generate_audio_track(
        descriptions: List[Dict],
        voice_config: Optional[Dict] = None
    ) -> str:
        """
        Generate audio track from description script

        Args:
            descriptions: List of description segments
            voice_config: Voice configuration options

        Returns:
            Path to generated audio file
        """
        if not descriptions:
            return None

        # Default voice config
        if not voice_config:
            voice_config = {"lang": "en", "tld": "com"}

        # Create output directory
        output_dir = os.path.join(settings.PROCESSED_DIR, "audio_descriptions")
        os.makedirs(output_dir, exist_ok=True)

        audio_segments = []

        for i, desc in enumerate(descriptions):
            # Generate TTS for each description
            tts = gTTS(
                text=desc["text"],
                lang=voice_config.get("lang", "en"),
                tld=voice_config.get("tld", "com")
            )

            # Save temporary file
            temp_path = os.path.join(output_dir, f"temp_{i}.mp3")
            tts.save(temp_path)

            # Load and adjust audio
            audio = AudioSegment.from_mp3(temp_path)

            # Adjust speed if needed to fit in the time slot
            available_duration = (desc["end_time"] - desc["start_time"]) * 1000  # ms
            if len(audio) > available_duration:
                # Speed up audio to fit
                speed_factor = len(audio) / available_duration
                audio = AudioDescriptionService._change_speed(audio, speed_factor)

            audio_segments.append({
                "audio": audio,
                "start": desc["start_time"] * 1000  # Convert to ms
            })

            # Clean up temp file
            os.remove(temp_path)

        # Combine all segments into final track
        # Calculate total duration based on last segment
        if audio_segments:
            last_segment = max(audio_segments, key=lambda x: x["start"])
            total_duration = int(last_segment["start"] + len(last_segment["audio"]))

            # Create silent base track
            final_track = AudioSegment.silent(duration=total_duration)

            # Overlay each description at its timestamp
            for segment in audio_segments:
                position = int(segment["start"])
                final_track = final_track.overlay(segment["audio"], position=position)

            # Export final track
            import uuid
            output_path = os.path.join(output_dir, f"description_{uuid.uuid4()}.mp3")
            final_track.export(output_path, format="mp3")

            return output_path

        return None

    @staticmethod
    def _change_speed(audio: AudioSegment, factor: float) -> AudioSegment:
        """Change audio playback speed"""
        # Simple speed change by modifying frame rate
        new_frame_rate = int(audio.frame_rate * factor)
        return audio._spawn(
            audio.raw_data,
            overrides={"frame_rate": new_frame_rate}
        ).set_frame_rate(audio.frame_rate)

    @staticmethod
    async def mix_with_original(
        original_video_path: str,
        description_audio_path: str,
        output_path: str,
        description_volume: float = 1.0
    ) -> str:
        """
        Mix audio description track with original video audio

        Args:
            original_video_path: Path to original video
            description_audio_path: Path to description audio
            output_path: Path for output video
            description_volume: Volume adjustment for descriptions

        Returns:
            Path to output video with mixed audio
        """
        import subprocess

        # FFmpeg command to mix audio tracks
        cmd = [
            'ffmpeg',
            '-i', original_video_path,
            '-i', description_audio_path,
            '-filter_complex',
            f'[0:a][1:a]amix=inputs=2:duration=first:weights=1 {description_volume}[aout]',
            '-map', '0:v',
            '-map', '[aout]',
            '-c:v', 'copy',
            '-y',
            output_path
        ]

        subprocess.run(cmd, capture_output=True)
        return output_path

    @staticmethod
    def find_dialogue_gaps(
        transcription_segments: List[Dict],
        min_gap: float = 2.0
    ) -> List[Dict]:
        """
        Find gaps between dialogue for inserting descriptions

        Args:
            transcription_segments: List of transcription segments
            min_gap: Minimum gap duration in seconds

        Returns:
            List of gaps with start and end times
        """
        gaps = []

        sorted_segments = sorted(transcription_segments, key=lambda x: x["start"])

        for i in range(len(sorted_segments) - 1):
            current_end = sorted_segments[i]["end"]
            next_start = sorted_segments[i + 1]["start"]
            gap_duration = next_start - current_end

            if gap_duration >= min_gap:
                gaps.append({
                    "start": current_end + 0.1,  # Small buffer
                    "end": next_start - 0.1,
                    "duration": gap_duration - 0.2
                })

        return gaps

    @staticmethod
    def validate_timing(
        descriptions: List[Dict],
        dialogue_segments: List[Dict]
    ) -> List[Dict]:
        """
        Validate that descriptions don't overlap with dialogue

        Returns list of any conflicts found
        """
        conflicts = []

        for desc in descriptions:
            desc_start = desc["start_time"]
            desc_end = desc["end_time"]

            for dialogue in dialogue_segments:
                dial_start = dialogue["start"]
                dial_end = dialogue["end"]

                # Check for overlap
                if desc_start < dial_end and desc_end > dial_start:
                    conflicts.append({
                        "description": desc,
                        "dialogue": dialogue,
                        "overlap_start": max(desc_start, dial_start),
                        "overlap_end": min(desc_end, dial_end)
                    })

        return conflicts
