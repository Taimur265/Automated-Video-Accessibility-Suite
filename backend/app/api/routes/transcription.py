from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.db.database import get_db
from app.models.models import Transcription, SourceVideo, CaptionTrack
from app.schemas.schemas import (
    TranscriptionCreate, TranscriptionUpdate, TranscriptionResponse,
    CaptionTrackCreate, CaptionTrackResponse, CaptionFormat
)
from app.services.transcription_service import TranscriptionService
from app.services.caption_export_service import CaptionExportService

router = APIRouter()


@router.post("/start", response_model=TranscriptionResponse)
async def start_transcription(
    request: TranscriptionCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Start transcription for a video"""
    # Verify video exists
    result = await db.execute(
        select(SourceVideo).where(SourceVideo.id == request.video_id)
    )
    video = result.scalar_one_or_none()

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    # Create transcription record
    db_transcription = Transcription(
        video_id=request.video_id,
        language=request.language,
        status="processing"
    )
    db.add(db_transcription)
    await db.commit()
    await db.refresh(db_transcription)

    # Start transcription in background
    background_tasks.add_task(
        process_transcription,
        db_transcription.id,
        video.storage_path,
        request.language
    )

    return db_transcription


async def process_transcription(
    transcription_id: int,
    video_path: str,
    language: str
):
    """Background task to process transcription"""
    from app.db.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        try:
            # Run transcription
            result = await TranscriptionService.transcribe_video(
                video_path, language
            )

            # Update transcription record
            stmt = select(Transcription).where(Transcription.id == transcription_id)
            db_result = await db.execute(stmt)
            transcription = db_result.scalar_one()

            transcription.full_text = result["full_text"]
            transcription.word_timestamps = result["word_timestamps"]
            transcription.confidence_score = result["confidence_score"]
            transcription.status = "draft"

            await db.commit()

        except Exception as e:
            # Update status to failed
            stmt = select(Transcription).where(Transcription.id == transcription_id)
            db_result = await db.execute(stmt)
            transcription = db_result.scalar_one()
            transcription.status = "failed"
            transcription.editor_notes = str(e)
            await db.commit()


@router.get("/{transcription_id}", response_model=TranscriptionResponse)
async def get_transcription(
    transcription_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get transcription by ID"""
    result = await db.execute(
        select(Transcription).where(Transcription.id == transcription_id)
    )
    transcription = result.scalar_one_or_none()

    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")

    return transcription


@router.get("/video/{video_id}", response_model=List[TranscriptionResponse])
async def get_video_transcriptions(
    video_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get all transcriptions for a video"""
    result = await db.execute(
        select(Transcription).where(Transcription.video_id == video_id)
    )
    return result.scalars().all()


@router.patch("/{transcription_id}", response_model=TranscriptionResponse)
async def update_transcription(
    transcription_id: int,
    update: TranscriptionUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update transcription content"""
    result = await db.execute(
        select(Transcription).where(Transcription.id == transcription_id)
    )
    transcription = result.scalar_one_or_none()

    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")

    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(transcription, field, value)

    await db.commit()
    await db.refresh(transcription)
    return transcription


@router.post("/{transcription_id}/approve", response_model=TranscriptionResponse)
async def approve_transcription(
    transcription_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Approve transcription and mark as final"""
    result = await db.execute(
        select(Transcription).where(Transcription.id == transcription_id)
    )
    transcription = result.scalar_one_or_none()

    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")

    transcription.status = "final"
    await db.commit()
    await db.refresh(transcription)
    return transcription


@router.post("/{transcription_id}/export")
async def export_captions(
    transcription_id: int,
    format: CaptionFormat,
    styling: dict = None,
    db: AsyncSession = Depends(get_db)
):
    """Export captions in specified format"""
    result = await db.execute(
        select(Transcription).where(Transcription.id == transcription_id)
    )
    transcription = result.scalar_one_or_none()

    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")

    if not transcription.word_timestamps:
        raise HTTPException(
            status_code=400,
            detail="Transcription has no timestamps"
        )

    # Convert word timestamps to segments
    segments = TranscriptionService.segment_by_sentences(
        transcription.word_timestamps
    )

    # Optimize timing
    optimized_segments = TranscriptionService.optimize_caption_timing(segments)

    # Export in requested format
    file_path = CaptionExportService.export_captions(
        optimized_segments,
        format.value,
        transcription_id,
        styling
    )

    # Save caption track record
    caption_track = CaptionTrack(
        transcription_id=transcription_id,
        format=format.value,
        styling_config=styling,
        file_path=file_path
    )
    db.add(caption_track)
    await db.commit()

    return {
        "file_path": file_path,
        "format": format.value,
        "download_url": f"/api/export/download/{file_path.split('/')[-1]}"
    }


@router.get("/{transcription_id}/segments")
async def get_caption_segments(
    transcription_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get optimized caption segments for editing"""
    result = await db.execute(
        select(Transcription).where(Transcription.id == transcription_id)
    )
    transcription = result.scalar_one_or_none()

    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")

    if not transcription.word_timestamps:
        return {"segments": []}

    # Convert to segments
    segments = TranscriptionService.segment_by_sentences(
        transcription.word_timestamps
    )

    # Optimize timing
    optimized_segments = TranscriptionService.optimize_caption_timing(segments)

    return {"segments": optimized_segments}
