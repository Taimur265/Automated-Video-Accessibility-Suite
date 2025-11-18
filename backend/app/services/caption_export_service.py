import os
from typing import List, Dict, Any, Optional
from datetime import timedelta
from app.core.config import settings


class CaptionExportService:
    """Service for exporting captions in various formats"""

    @staticmethod
    def format_timestamp_srt(seconds: float) -> str:
        """Format timestamp for SRT format (HH:MM:SS,mmm)"""
        td = timedelta(seconds=seconds)
        hours, remainder = divmod(td.seconds, 3600)
        minutes, secs = divmod(remainder, 60)
        milliseconds = int(td.microseconds / 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

    @staticmethod
    def format_timestamp_vtt(seconds: float) -> str:
        """Format timestamp for VTT format (HH:MM:SS.mmm)"""
        td = timedelta(seconds=seconds)
        hours, remainder = divmod(td.seconds, 3600)
        minutes, secs = divmod(remainder, 60)
        milliseconds = int(td.microseconds / 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{milliseconds:03d}"

    @staticmethod
    def export_srt(
        segments: List[Dict],
        output_path: str,
        styling: Optional[Dict] = None
    ) -> str:
        """
        Export captions in SRT format

        Args:
            segments: List of caption segments with text, start, end
            output_path: Path to save the SRT file
            styling: Optional styling configuration (ignored for SRT)

        Returns:
            Path to the exported file
        """
        srt_content = []

        for i, segment in enumerate(segments, 1):
            start = CaptionExportService.format_timestamp_srt(segment["start"])
            end = CaptionExportService.format_timestamp_srt(segment["end"])
            text = segment["text"]

            srt_content.append(f"{i}")
            srt_content.append(f"{start} --> {end}")
            srt_content.append(text)
            srt_content.append("")

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(srt_content))

        return output_path

    @staticmethod
    def export_vtt(
        segments: List[Dict],
        output_path: str,
        styling: Optional[Dict] = None
    ) -> str:
        """
        Export captions in WebVTT format

        Args:
            segments: List of caption segments with text, start, end
            output_path: Path to save the VTT file
            styling: Optional styling configuration

        Returns:
            Path to the exported file
        """
        vtt_content = ["WEBVTT", ""]

        # Add optional styling
        if styling:
            if "font" in styling:
                vtt_content.append(f"NOTE Font: {styling['font']}")
            if "color" in styling:
                vtt_content.append(f"NOTE Color: {styling['color']}")
            vtt_content.append("")

        for i, segment in enumerate(segments, 1):
            start = CaptionExportService.format_timestamp_vtt(segment["start"])
            end = CaptionExportService.format_timestamp_vtt(segment["end"])
            text = segment["text"]

            # Optional cue identifier
            vtt_content.append(f"{i}")

            # Timestamp line with optional positioning
            timestamp_line = f"{start} --> {end}"
            if styling and "position" in styling:
                timestamp_line += f" position:{styling['position']}%"
            if styling and "align" in styling:
                timestamp_line += f" align:{styling['align']}"

            vtt_content.append(timestamp_line)

            # Text with optional styling
            if styling and "class" in styling:
                text = f"<c.{styling['class']}>{text}</c>"

            vtt_content.append(text)
            vtt_content.append("")

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(vtt_content))

        return output_path

    @staticmethod
    def export_ttml(
        segments: List[Dict],
        output_path: str,
        styling: Optional[Dict] = None
    ) -> str:
        """
        Export captions in TTML format

        Args:
            segments: List of caption segments with text, start, end
            output_path: Path to save the TTML file
            styling: Optional styling configuration

        Returns:
            Path to the exported file
        """
        # Default styling
        font_family = styling.get("font", "Arial") if styling else "Arial"
        font_size = styling.get("fontSize", "100%") if styling else "100%"
        color = styling.get("color", "white") if styling else "white"
        background = styling.get("background", "black") if styling else "black"

        ttml_content = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<tt xmlns="http://www.w3.org/ns/ttml" xmlns:tts="http://www.w3.org/ns/ttml#styling">',
            '  <head>',
            '    <styling>',
            f'      <style xml:id="defaultStyle" tts:fontFamily="{font_family}" '
            f'tts:fontSize="{font_size}" tts:color="{color}" tts:backgroundColor="{background}"/>',
            '    </styling>',
            '  </head>',
            '  <body>',
            '    <div>'
        ]

        for segment in segments:
            start = CaptionExportService._format_ttml_time(segment["start"])
            end = CaptionExportService._format_ttml_time(segment["end"])
            text = segment["text"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

            ttml_content.append(
                f'      <p begin="{start}" end="{end}" style="defaultStyle">{text}</p>'
            )

        ttml_content.extend([
            '    </div>',
            '  </body>',
            '</tt>'
        ])

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(ttml_content))

        return output_path

    @staticmethod
    def _format_ttml_time(seconds: float) -> str:
        """Format timestamp for TTML format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"

    @staticmethod
    def export_scc(
        segments: List[Dict],
        output_path: str,
        styling: Optional[Dict] = None
    ) -> str:
        """
        Export captions in SCC (Scenarist Closed Caption) format
        Note: This is a simplified implementation

        Args:
            segments: List of caption segments with text, start, end
            output_path: Path to save the SCC file
            styling: Optional styling configuration

        Returns:
            Path to the exported file
        """
        scc_content = [
            "Scenarist_SCC V1.0",
            ""
        ]

        for segment in segments:
            timecode = CaptionExportService._format_scc_timecode(segment["start"])
            # SCC uses specific control codes - simplified version
            text = segment["text"][:32]  # SCC has character limits per line

            # Convert to SCC format (simplified - real SCC uses specific byte encoding)
            scc_content.append(f"{timecode}\t{text}")

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(scc_content))

        return output_path

    @staticmethod
    def _format_scc_timecode(seconds: float, frame_rate: float = 29.97) -> str:
        """Format timestamp for SCC format (HH:MM:SS:FF)"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        frames = int((seconds % 1) * frame_rate)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}:{frames:02d}"

    @staticmethod
    def export_captions(
        segments: List[Dict],
        format: str,
        transcription_id: int,
        styling: Optional[Dict] = None
    ) -> str:
        """
        Export captions in the specified format

        Args:
            segments: List of caption segments
            format: Export format (srt, vtt, ttml, scc)
            transcription_id: ID for file naming
            styling: Optional styling configuration

        Returns:
            Path to the exported file
        """
        # Create output directory if needed
        output_dir = os.path.join(settings.PROCESSED_DIR, "captions")
        os.makedirs(output_dir, exist_ok=True)

        # Generate output path
        output_path = os.path.join(
            output_dir,
            f"transcription_{transcription_id}.{format}"
        )

        # Export based on format
        format_lower = format.lower()

        if format_lower == "srt":
            return CaptionExportService.export_srt(segments, output_path, styling)
        elif format_lower == "vtt":
            return CaptionExportService.export_vtt(segments, output_path, styling)
        elif format_lower == "ttml":
            return CaptionExportService.export_ttml(segments, output_path, styling)
        elif format_lower == "scc":
            return CaptionExportService.export_scc(segments, output_path, styling)
        else:
            raise ValueError(f"Unsupported caption format: {format}")

    @staticmethod
    def parse_srt(file_path: str) -> List[Dict]:
        """Parse an SRT file into segments"""
        segments = []

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Split by double newlines (caption blocks)
        blocks = content.strip().split('\n\n')

        for block in blocks:
            lines = block.strip().split('\n')
            if len(lines) >= 3:
                # Parse timestamp
                timestamp_line = lines[1]
                start_str, end_str = timestamp_line.split(' --> ')

                start = CaptionExportService._parse_srt_timestamp(start_str)
                end = CaptionExportService._parse_srt_timestamp(end_str)

                # Join text lines
                text = ' '.join(lines[2:])

                segments.append({
                    "text": text,
                    "start": start,
                    "end": end
                })

        return segments

    @staticmethod
    def _parse_srt_timestamp(timestamp: str) -> float:
        """Parse SRT timestamp to seconds"""
        timestamp = timestamp.strip().replace(',', '.')
        parts = timestamp.split(':')
        hours = int(parts[0])
        minutes = int(parts[1])
        seconds = float(parts[2])
        return hours * 3600 + minutes * 60 + seconds
