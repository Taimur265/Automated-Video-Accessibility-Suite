from typing import List, Dict, Any, Optional
from deep_translator import GoogleTranslator
import json


class TranslationService:
    """Service for translating captions and generating dubbed audio"""

    # Supported languages mapping
    SUPPORTED_LANGUAGES = {
        "en": "english", "es": "spanish", "fr": "french", "de": "german",
        "it": "italian", "pt": "portuguese", "ru": "russian", "ja": "japanese",
        "ko": "korean", "zh-CN": "chinese (simplified)", "zh-TW": "chinese (traditional)",
        "ar": "arabic", "hi": "hindi", "bn": "bengali", "pa": "punjabi",
        "vi": "vietnamese", "th": "thai", "nl": "dutch", "sv": "swedish",
        "pl": "polish", "tr": "turkish", "uk": "ukrainian", "cs": "czech",
        "el": "greek", "he": "hebrew", "id": "indonesian", "ms": "malay",
        "fil": "filipino", "ro": "romanian", "hu": "hungarian", "da": "danish",
        "fi": "finnish", "no": "norwegian", "sk": "slovak", "bg": "bulgarian",
        "hr": "croatian", "lt": "lithuanian", "lv": "latvian", "et": "estonian",
        "sl": "slovenian", "sw": "swahili", "ta": "tamil", "te": "telugu",
        "mr": "marathi", "ur": "urdu", "fa": "persian"
    }

    @staticmethod
    def get_supported_languages() -> Dict[str, str]:
        """Get list of supported languages"""
        return TranslationService.SUPPORTED_LANGUAGES

    @staticmethod
    async def translate_text(
        text: str,
        source_language: str,
        target_language: str
    ) -> str:
        """
        Translate text from source to target language

        Args:
            text: Text to translate
            source_language: Source language code
            target_language: Target language code

        Returns:
            Translated text
        """
        try:
            translator = GoogleTranslator(source=source_language, target=target_language)
            translated = translator.translate(text)
            return translated
        except Exception as e:
            raise Exception(f"Translation failed: {str(e)}")

    @staticmethod
    async def translate_segments(
        segments: List[Dict],
        source_language: str,
        target_language: str
    ) -> List[Dict]:
        """
        Translate caption segments while preserving timing

        Args:
            segments: List of segments with text, start, end
            source_language: Source language code
            target_language: Target language code

        Returns:
            Translated segments with original timing
        """
        translated_segments = []
        translator = GoogleTranslator(source=source_language, target=target_language)

        for segment in segments:
            try:
                translated_text = translator.translate(segment["text"])
                translated_segments.append({
                    "text": translated_text,
                    "start": segment["start"],
                    "end": segment["end"],
                    "original_text": segment["text"]
                })
            except Exception as e:
                # Keep original if translation fails
                translated_segments.append({
                    "text": segment["text"],
                    "start": segment["start"],
                    "end": segment["end"],
                    "error": str(e)
                })

        return translated_segments

    @staticmethod
    async def batch_translate(
        texts: List[str],
        source_language: str,
        target_language: str
    ) -> List[str]:
        """
        Translate multiple texts in batch

        Args:
            texts: List of texts to translate
            source_language: Source language code
            target_language: Target language code

        Returns:
            List of translated texts
        """
        translator = GoogleTranslator(source=source_language, target=target_language)
        translated = []

        # Process in chunks to avoid rate limits
        chunk_size = 50
        for i in range(0, len(texts), chunk_size):
            chunk = texts[i:i + chunk_size]
            for text in chunk:
                try:
                    result = translator.translate(text)
                    translated.append(result)
                except Exception:
                    translated.append(text)

        return translated

    @staticmethod
    def detect_cultural_adaptations(
        original: str,
        translated: str,
        target_language: str
    ) -> List[Dict]:
        """
        Identify cultural adaptations needed in translation

        Returns list of potential adaptations needed
        """
        adaptations = []

        # Check for common patterns that might need adaptation
        # This is a simplified version - real implementation would be more sophisticated

        # Check for measurement units
        if any(unit in original.lower() for unit in ["mile", "foot", "inch", "pound", "fahrenheit"]):
            adaptations.append({
                "type": "measurement",
                "suggestion": "Consider converting to metric units",
                "original_text": original
            })

        # Check for currency
        if "$" in original or "dollar" in original.lower():
            adaptations.append({
                "type": "currency",
                "suggestion": "Consider localizing currency references",
                "original_text": original
            })

        # Check for date formats (simplified)
        import re
        date_pattern = r'\d{1,2}/\d{1,2}/\d{2,4}'
        if re.search(date_pattern, original):
            adaptations.append({
                "type": "date_format",
                "suggestion": "Adjust date format for target locale",
                "original_text": original
            })

        return adaptations

    @staticmethod
    async def create_translation_memory(
        segments: List[Dict],
        target_language: str
    ) -> Dict[str, str]:
        """
        Create a translation memory for consistency

        Args:
            segments: Translated segments
            target_language: Target language code

        Returns:
            Dictionary mapping original to translated phrases
        """
        memory = {}

        for segment in segments:
            if "original_text" in segment:
                # Extract key phrases (simplified - would use NLP in production)
                words = segment["original_text"].split()
                translated_words = segment["text"].split()

                # Store word-level mappings for consistency
                for i, word in enumerate(words):
                    if i < len(translated_words):
                        word_lower = word.lower().strip('.,!?')
                        if len(word_lower) > 3:  # Skip short words
                            memory[word_lower] = translated_words[i] if i < len(translated_words) else word

        return memory

    @staticmethod
    def apply_translation_memory(
        text: str,
        memory: Dict[str, str]
    ) -> str:
        """
        Apply translation memory for consistency

        Args:
            text: Text to check
            memory: Translation memory dictionary

        Returns:
            Text with consistent translations applied
        """
        words = text.split()
        result = []

        for word in words:
            word_lower = word.lower().strip('.,!?')
            if word_lower in memory:
                # Preserve original punctuation/capitalization
                replacement = memory[word_lower]
                if word[0].isupper():
                    replacement = replacement.capitalize()
                if word.endswith(('.', ',', '!', '?')):
                    replacement += word[-1]
                result.append(replacement)
            else:
                result.append(word)

        return ' '.join(result)
