from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import os

from app.db.database import get_db
from app.models.models import CaptionTrack, Transcription, AudioDescription
from app.core.config import settings

router = APIRouter()


@router.get("/download/{filename}")
async def download_file(filename: str):
    """Download an exported file"""
    # Check in processed directory
    for subdir in ["captions", "audio_descriptions", "compliance_reports"]:
        file_path = os.path.join(settings.PROCESSED_DIR, subdir, filename)
        if os.path.exists(file_path):
            return FileResponse(
                file_path,
                filename=filename,
                media_type="application/octet-stream"
            )

    # Check directly in processed directory
    file_path = os.path.join(settings.PROCESSED_DIR, filename)
    if os.path.exists(file_path):
        return FileResponse(
            file_path,
            filename=filename,
            media_type="application/octet-stream"
        )

    raise HTTPException(status_code=404, detail="File not found")


@router.get("/video/{video_id}/all")
async def export_all_assets(
    video_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get all exported assets for a video"""
    assets = {
        "video_id": video_id,
        "captions": [],
        "audio_descriptions": [],
        "translations": []
    }

    # Get caption tracks
    result = await db.execute(
        select(CaptionTrack)
        .join(Transcription)
        .where(Transcription.video_id == video_id)
    )
    caption_tracks = result.scalars().all()

    for track in caption_tracks:
        if track.file_path:
            assets["captions"].append({
                "format": track.format,
                "download_url": f"/api/export/download/{track.file_path.split('/')[-1]}"
            })

    # Get audio description tracks
    desc_result = await db.execute(
        select(AudioDescription).where(AudioDescription.video_id == video_id)
    )
    descriptions = desc_result.scalars().all()

    for desc in descriptions:
        if desc.audio_file_path:
            assets["audio_descriptions"].append({
                "id": desc.id,
                "download_url": f"/api/export/download/{desc.audio_file_path.split('/')[-1]}"
            })

    return assets


@router.post("/caption-track/{track_id}/host")
async def host_caption_file(
    track_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Generate hosted URL for caption file"""
    result = await db.execute(
        select(CaptionTrack).where(CaptionTrack.id == track_id)
    )
    track = result.scalar_one_or_none()

    if not track:
        raise HTTPException(status_code=404, detail="Caption track not found")

    if not track.file_path:
        raise HTTPException(status_code=400, detail="No caption file generated")

    filename = track.file_path.split('/')[-1]

    return {
        "hosted_url": f"/api/export/download/{filename}",
        "format": track.format,
        "embed_code": f'<track kind="captions" src="/api/export/download/{filename}" srclang="en" label="English">'
    }


@router.get("/embed-code/{video_id}")
async def get_embed_codes(
    video_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Generate embed codes for video accessibility features"""
    # Get caption tracks
    result = await db.execute(
        select(CaptionTrack)
        .join(Transcription)
        .where(Transcription.video_id == video_id)
    )
    caption_tracks = result.scalars().all()

    embed_codes = []

    for track in caption_tracks:
        if track.file_path:
            filename = track.file_path.split('/')[-1]

            # Get language from transcription
            trans_result = await db.execute(
                select(Transcription).where(Transcription.id == track.transcription_id)
            )
            transcription = trans_result.scalar_one_or_none()
            language = transcription.language if transcription else "en"

            embed_codes.append({
                "format": track.format,
                "language": language,
                "code": f'<track kind="captions" src="/api/export/download/{filename}" srclang="{language}" label="{language.upper()}">'
            })

    return {
        "video_id": video_id,
        "embed_codes": embed_codes
    }


@router.post("/youtube/{video_id}")
async def export_for_youtube(
    video_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Prepare captions for YouTube upload"""
    # Get VTT or SRT caption tracks
    result = await db.execute(
        select(CaptionTrack)
        .join(Transcription)
        .where(
            Transcription.video_id == video_id,
            CaptionTrack.format.in_(["vtt", "srt"])
        )
    )
    tracks = result.scalars().all()

    if not tracks:
        raise HTTPException(
            status_code=404,
            detail="No compatible caption tracks found"
        )

    youtube_files = []
    for track in tracks:
        if track.file_path:
            filename = track.file_path.split('/')[-1]
            youtube_files.append({
                "format": track.format,
                "download_url": f"/api/export/download/{filename}",
                "youtube_compatible": True
            })

    return {
        "video_id": video_id,
        "files": youtube_files,
        "instructions": "Upload these caption files directly to YouTube Studio"
    }
