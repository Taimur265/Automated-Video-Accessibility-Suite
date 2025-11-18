from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.db.database import get_db
from app.models.models import Translation, Transcription, DubbedAudio
from app.schemas.schemas import (
    TranslationCreate, TranslationUpdate, TranslationResponse
)
from app.services.translation_service import TranslationService
from app.services.transcription_service import TranscriptionService

router = APIRouter()


@router.get("/languages")
async def get_supported_languages():
    """Get list of supported languages for translation"""
    return TranslationService.get_supported_languages()


@router.post("/", response_model=TranslationResponse)
async def create_translation(
    request: TranslationCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Request translation to a target language"""
    # Verify source transcription exists
    result = await db.execute(
        select(Transcription).where(Transcription.id == request.source_transcription_id)
    )
    transcription = result.scalar_one_or_none()

    if not transcription:
        raise HTTPException(status_code=404, detail="Source transcription not found")

    # Create translation record
    db_translation = Translation(
        source_transcription_id=request.source_transcription_id,
        target_language=request.target_language,
        translation_method=request.translation_method,
        status="processing"
    )
    db.add(db_translation)
    await db.commit()
    await db.refresh(db_translation)

    # Start translation in background
    background_tasks.add_task(
        process_translation,
        db_translation.id,
        transcription.id,
        request.target_language
    )

    return db_translation


async def process_translation(
    translation_id: int,
    transcription_id: int,
    target_language: str
):
    """Background task to process translation"""
    from app.db.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        try:
            # Get source transcription
            result = await db.execute(
                select(Transcription).where(Transcription.id == transcription_id)
            )
            transcription = result.scalar_one()

            # Get source language
            source_language = transcription.language or "en"

            # Translate full text
            translated_text = await TranslationService.translate_text(
                transcription.full_text,
                source_language,
                target_language
            )

            # If we have timestamps, translate segments
            translated_timestamps = None
            if transcription.word_timestamps:
                segments = TranscriptionService.segment_by_sentences(
                    transcription.word_timestamps
                )
                translated_timestamps = await TranslationService.translate_segments(
                    segments,
                    source_language,
                    target_language
                )

            # Detect cultural adaptations
            adaptations = TranslationService.detect_cultural_adaptations(
                transcription.full_text,
                translated_text,
                target_language
            )

            # Update translation record
            stmt = select(Translation).where(Translation.id == translation_id)
            db_result = await db.execute(stmt)
            translation = db_result.scalar_one()

            translation.translated_text = translated_text
            translation.translated_timestamps = translated_timestamps
            translation.cultural_adaptations = adaptations
            translation.status = "draft"

            await db.commit()

        except Exception as e:
            stmt = select(Translation).where(Translation.id == translation_id)
            db_result = await db.execute(stmt)
            translation = db_result.scalar_one()
            translation.status = "failed"
            await db.commit()


@router.get("/{translation_id}", response_model=TranslationResponse)
async def get_translation(
    translation_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get translation by ID"""
    result = await db.execute(
        select(Translation).where(Translation.id == translation_id)
    )
    translation = result.scalar_one_or_none()

    if not translation:
        raise HTTPException(status_code=404, detail="Translation not found")

    return translation


@router.get("/transcription/{transcription_id}", response_model=List[TranslationResponse])
async def get_transcription_translations(
    transcription_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get all translations for a transcription"""
    result = await db.execute(
        select(Translation).where(Translation.source_transcription_id == transcription_id)
    )
    return result.scalars().all()


@router.patch("/{translation_id}", response_model=TranslationResponse)
async def update_translation(
    translation_id: int,
    update: TranslationUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update translation content"""
    result = await db.execute(
        select(Translation).where(Translation.id == translation_id)
    )
    translation = result.scalar_one_or_none()

    if not translation:
        raise HTTPException(status_code=404, detail="Translation not found")

    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(translation, field, value)

    await db.commit()
    await db.refresh(translation)
    return translation


@router.post("/{translation_id}/generate-dubbed-audio")
async def generate_dubbed_audio(
    translation_id: int,
    voice_config: dict = None,
    db: AsyncSession = Depends(get_db)
):
    """Generate dubbed audio from translation"""
    result = await db.execute(
        select(Translation).where(Translation.id == translation_id)
    )
    translation = result.scalar_one_or_none()

    if not translation:
        raise HTTPException(status_code=404, detail="Translation not found")

    if not translation.translated_timestamps:
        raise HTTPException(
            status_code=400,
            detail="Translation has no timestamps for dubbing"
        )

    # This would integrate with TTS service
    # Placeholder for now
    return {
        "message": "Dubbed audio generation started",
        "translation_id": translation_id,
        "voice_config": voice_config
    }


@router.post("/{translation_id}/export")
async def export_translated_captions(
    translation_id: int,
    format: str = "srt",
    db: AsyncSession = Depends(get_db)
):
    """Export translated captions in specified format"""
    from app.services.caption_export_service import CaptionExportService

    result = await db.execute(
        select(Translation).where(Translation.id == translation_id)
    )
    translation = result.scalar_one_or_none()

    if not translation:
        raise HTTPException(status_code=404, detail="Translation not found")

    if not translation.translated_timestamps:
        raise HTTPException(
            status_code=400,
            detail="Translation has no timestamps for export"
        )

    # Export captions
    file_path = CaptionExportService.export_captions(
        translation.translated_timestamps,
        format,
        f"translation_{translation_id}",
        None
    )

    return {
        "file_path": file_path,
        "format": format,
        "download_url": f"/api/export/download/{file_path.split('/')[-1]}"
    }
