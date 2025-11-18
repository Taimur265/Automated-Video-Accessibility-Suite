import whisper
import torch
import os
from typing import Dict, List, Any, Optional
from app.core.config import settings
from app.services.video_service import VideoService


class TranscriptionService:
    """Service for audio transcription using Whisper"""

    _model = None

    @classmethod
    def get_model(cls):
        """Load Whisper model (lazy loading)"""
        if cls._model is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            cls._model = whisper.load_model(settings.WHISPER_MODEL, device=device)
        return cls._model

    @staticmethod
    async def transcribe_video(video_path: str, language: str = None) -> Dict[str, Any]:
        """
        Transcribe video using Whisper
        Returns transcription with word-level timestamps
        """
        # Extract audio from video
        audio_path = await VideoService.extract_audio(video_path)

        try:
            model = TranscriptionService.get_model()

            # Transcribe with word timestamps
            result = model.transcribe(
                audio_path,
                language=language,
                word_timestamps=True,
                verbose=False
            )

            # Process results
            full_text = result["text"].strip()
            segments = result.get("segments", [])

            # Extract word-level timestamps
            word_timestamps = []
            for segment in segments:
                for word_info in segment.get("words", []):
                    word_timestamps.append({
                        "word": word_info["word"].strip(),
                        "start": round(word_info["start"], 3),
                        "end": round(word_info["end"], 3),
                        "confidence": round(word_info.get("probability", 0.0), 3)
                    })

            # Calculate overall confidence
            if word_timestamps:
                avg_confidence = sum(w["confidence"] for w in word_timestamps) / len(word_timestamps)
            else:
                avg_confidence = 0.0

            return {
                "full_text": full_text,
                "word_timestamps": word_timestamps,
                "segments": segments,
                "language": result.get("language", language or "en"),
                "confidence_score": round(avg_confidence, 3)
            }

        finally:
            # Clean up extracted audio
            if os.path.exists(audio_path):
                os.remove(audio_path)

    @staticmethod
    def detect_language(audio_path: str) -> str:
        """Detect the language of audio content"""
        model = TranscriptionService.get_model()

        # Load audio and pad/trim to 30 seconds
        audio = whisper.load_audio(audio_path)
        audio = whisper.pad_or_trim(audio)

        # Make log-Mel spectrogram
        mel = whisper.log_mel_spectrogram(audio).to(model.device)

        # Detect language
        _, probs = model.detect_language(mel)
        detected_language = max(probs, key=probs.get)

        return detected_language

    @staticmethod
    def segment_by_sentences(word_timestamps: List[Dict]) -> List[Dict]:
        """
        Group words into sentence-level segments for captions
        """
        if not word_timestamps:
            return []

        sentences = []
        current_sentence = {
            "text": "",
            "words": [],
            "start": None,
            "end": None
        }

        sentence_endings = {'.', '!', '?'}

        for word_info in word_timestamps:
            word = word_info["word"]

            if current_sentence["start"] is None:
                current_sentence["start"] = word_info["start"]

            current_sentence["text"] += word + " "
            current_sentence["words"].append(word_info)
            current_sentence["end"] = word_info["end"]

            # Check if word ends a sentence
            if word and word[-1] in sentence_endings:
                current_sentence["text"] = current_sentence["text"].strip()
                sentences.append(current_sentence)
                current_sentence = {
                    "text": "",
                    "words": [],
                    "start": None,
                    "end": None
                }

        # Add remaining text as final sentence
        if current_sentence["text"].strip():
            current_sentence["text"] = current_sentence["text"].strip()
            sentences.append(current_sentence)

        return sentences

    @staticmethod
    def optimize_caption_timing(
        segments: List[Dict],
        max_chars_per_line: int = 42,
        max_duration: float = 7.0,
        min_duration: float = 1.0
    ) -> List[Dict]:
        """
        Optimize caption segments for readability
        """
        optimized = []

        for segment in segments:
            text = segment["text"]
            start = segment["start"]
            end = segment["end"]
            duration = end - start

            # If segment is too long, split it
            if len(text) > max_chars_per_line * 2 or duration > max_duration:
                words = segment.get("words", [])
                if words:
                    # Split into smaller chunks
                    chunks = TranscriptionService._split_segment(
                        words, max_chars_per_line, max_duration
                    )
                    optimized.extend(chunks)
                else:
                    optimized.append(segment)
            else:
                # Ensure minimum duration
                if duration < min_duration:
                    segment["end"] = start + min_duration
                optimized.append(segment)

        return optimized

    @staticmethod
    def _split_segment(
        words: List[Dict],
        max_chars: int,
        max_duration: float
    ) -> List[Dict]:
        """Split a segment into smaller chunks"""
        chunks = []
        current_chunk = {
            "text": "",
            "words": [],
            "start": None,
            "end": None
        }

        for word_info in words:
            word = word_info["word"]

            # Check if adding this word would exceed limits
            new_text = current_chunk["text"] + word + " "
            if current_chunk["start"]:
                new_duration = word_info["end"] - current_chunk["start"]
            else:
                new_duration = 0

            if (len(new_text) > max_chars or new_duration > max_duration) and current_chunk["text"]:
                # Save current chunk and start new one
                current_chunk["text"] = current_chunk["text"].strip()
                chunks.append(current_chunk)
                current_chunk = {
                    "text": "",
                    "words": [],
                    "start": None,
                    "end": None
                }

            # Add word to current chunk
            if current_chunk["start"] is None:
                current_chunk["start"] = word_info["start"]

            current_chunk["text"] += word + " "
            current_chunk["words"].append(word_info)
            current_chunk["end"] = word_info["end"]

        # Add final chunk
        if current_chunk["text"].strip():
            current_chunk["text"] = current_chunk["text"].strip()
            chunks.append(current_chunk)

        return chunks
