from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional

from app.db.database import get_db
from app.models.models import AudioDescription, SourceVideo, Transcription
from app.schemas.schemas import (
    AudioDescriptionCreate, AudioDescriptionUpdate, AudioDescriptionResponse
)
from app.services.audio_description_service import AudioDescriptionService

router = APIRouter()


@router.post("/generate", response_model=AudioDescriptionResponse)
async def generate_audio_description(
    request: AudioDescriptionCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Generate audio description for a video"""
    # Verify video exists
    result = await db.execute(
        select(SourceVideo).where(SourceVideo.id == request.video_id)
    )
    video = result.scalar_one_or_none()

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    # Create audio description record
    db_description = AudioDescription(
        video_id=request.video_id,
        status="processing"
    )
    db.add(db_description)
    await db.commit()
    await db.refresh(db_description)

    # Start generation in background
    background_tasks.add_task(
        process_audio_description,
        db_description.id,
        video.id
    )

    return db_description


async def process_audio_description(
    description_id: int,
    video_id: int
):
    """Background task to generate audio description"""
    from app.db.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        try:
            # Get transcription for dialogue timing
            result = await db.execute(
                select(Transcription).where(Transcription.video_id == video_id)
            )
            transcription = result.scalar_one_or_none()

            if transcription and transcription.word_timestamps:
                # Find gaps between dialogue
                segments = []
                for ts in transcription.word_timestamps:
                    segments.append({
                        "start": ts["start"],
                        "end": ts["end"],
                        "text": ts["word"]
                    })

                gaps = AudioDescriptionService.find_dialogue_gaps(segments)
            else:
                gaps = []

            # Placeholder video analysis (would use CV models)
            video_analysis = {
                "scenes": [
                    {"start": 0, "end": 10, "description": "Scene description placeholder"}
                ]
            }

            # Generate description script
            descriptions = await AudioDescriptionService.generate_description_script(
                video_analysis, gaps
            )

            # Update record
            stmt = select(AudioDescription).where(AudioDescription.id == description_id)
            db_result = await db.execute(stmt)
            audio_desc = db_result.scalar_one()

            audio_desc.description_script = descriptions
            audio_desc.status = "draft"

            await db.commit()

        except Exception as e:
            stmt = select(AudioDescription).where(AudioDescription.id == description_id)
            db_result = await db.execute(stmt)
            audio_desc = db_result.scalar_one()
            audio_desc.status = "failed"
            audio_desc.reviewer_notes = str(e)
            await db.commit()


@router.get("/{description_id}", response_model=AudioDescriptionResponse)
async def get_audio_description(
    description_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get audio description by ID"""
    result = await db.execute(
        select(AudioDescription).where(AudioDescription.id == description_id)
    )
    description = result.scalar_one_or_none()

    if not description:
        raise HTTPException(status_code=404, detail="Audio description not found")

    return description


@router.get("/video/{video_id}", response_model=List[AudioDescriptionResponse])
async def get_video_descriptions(
    video_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get all audio descriptions for a video"""
    result = await db.execute(
        select(AudioDescription).where(AudioDescription.video_id == video_id)
    )
    return result.scalars().all()


@router.patch("/{description_id}", response_model=AudioDescriptionResponse)
async def update_audio_description(
    description_id: int,
    update: AudioDescriptionUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update audio description content"""
    result = await db.execute(
        select(AudioDescription).where(AudioDescription.id == description_id)
    )
    description = result.scalar_one_or_none()

    if not description:
        raise HTTPException(status_code=404, detail="Audio description not found")

    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(description, field, value)

    await db.commit()
    await db.refresh(description)
    return description


@router.post("/{description_id}/generate-audio")
async def generate_audio_track(
    description_id: int,
    voice_config: Optional[dict] = None,
    db: AsyncSession = Depends(get_db)
):
    """Generate audio track from description script"""
    result = await db.execute(
        select(AudioDescription).where(AudioDescription.id == description_id)
    )
    description = result.scalar_one_or_none()

    if not description:
        raise HTTPException(status_code=404, detail="Audio description not found")

    if not description.description_script:
        raise HTTPException(
            status_code=400,
            detail="No description script to generate audio from"
        )

    # Generate audio
    audio_path = await AudioDescriptionService.generate_audio_track(
        description.description_script,
        voice_config or description.voice_config
    )

    # Update record
    description.audio_file_path = audio_path
    description.voice_config = voice_config or description.voice_config
    await db.commit()

    return {
        "audio_path": audio_path,
        "download_url": f"/api/export/download/{audio_path.split('/')[-1]}" if audio_path else None
    }


@router.post("/{description_id}/validate")
async def validate_description_timing(
    description_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Validate that descriptions don't overlap with dialogue"""
    result = await db.execute(
        select(AudioDescription).where(AudioDescription.id == description_id)
    )
    description = result.scalar_one_or_none()

    if not description:
        raise HTTPException(status_code=404, detail="Audio description not found")

    # Get transcription for comparison
    trans_result = await db.execute(
        select(Transcription).where(Transcription.video_id == description.video_id)
    )
    transcription = trans_result.scalar_one_or_none()

    if not transcription or not transcription.word_timestamps:
        return {"conflicts": [], "valid": True}

    # Convert timestamps to segments
    dialogue_segments = []
    for ts in transcription.word_timestamps:
        dialogue_segments.append({
            "start": ts["start"],
            "end": ts["end"]
        })

    # Check for conflicts
    conflicts = AudioDescriptionService.validate_timing(
        description.description_script or [],
        dialogue_segments
    )

    return {
        "conflicts": conflicts,
        "valid": len(conflicts) == 0
    }
