from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional

from app.db.database import get_db
from app.models.models import Project, SourceVideo
from app.schemas.schemas import (
    ProjectCreate, ProjectUpdate, ProjectResponse,
    VideoUploadResponse
)
from app.services.video_service import VideoService

router = APIRouter()


@router.post("/", response_model=ProjectResponse)
async def create_project(
    project: ProjectCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new accessibility project"""
    db_project = Project(**project.model_dump())
    db.add(db_project)
    await db.commit()
    await db.refresh(db_project)
    return db_project


@router.get("/", response_model=List[ProjectResponse])
async def list_projects(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """List all projects with optional filtering"""
    query = select(Project)

    if status:
        query = query.where(Project.status == status)

    query = query.offset(skip).limit(limit).order_by(Project.created_at.desc())

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get project by ID"""
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return project


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project_update: ProjectUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update project details"""
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    update_data = project_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)

    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}")
async def delete_project(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete project and all associated data"""
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    await db.delete(project)
    await db.commit()

    return {"message": "Project deleted successfully"}


@router.post("/{project_id}/upload", response_model=VideoUploadResponse)
async def upload_video(
    project_id: int,
    file: UploadFile = File(...),
    original_language: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """Upload a video file to a project"""
    # Verify project exists
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Validate file type
    allowed_types = ["video/mp4", "video/mpeg", "video/quicktime", "video/x-msvideo", "video/webm"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_types)}"
        )

    # Save video and get metadata
    video_data = await VideoService.save_uploaded_video(file, project_id)

    # Create database record
    db_video = SourceVideo(
        project_id=project_id,
        filename=video_data["filename"],
        storage_path=video_data["storage_path"],
        file_size=video_data["file_size"],
        duration=video_data.get("duration"),
        resolution=video_data.get("resolution"),
        audio_track_count=video_data.get("audio_track_count", 1),
        original_language=original_language or project.source_language
    )

    db.add(db_video)
    await db.commit()
    await db.refresh(db_video)

    return db_video


@router.get("/{project_id}/videos", response_model=List[VideoUploadResponse])
async def list_project_videos(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """List all videos in a project"""
    result = await db.execute(
        select(SourceVideo).where(SourceVideo.project_id == project_id)
    )
    return result.scalars().all()


@router.get("/{project_id}/status")
async def get_project_status(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get detailed project status including progress on all features"""
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Get video count
    video_result = await db.execute(
        select(SourceVideo).where(SourceVideo.project_id == project_id)
    )
    videos = video_result.scalars().all()

    return {
        "project_id": project_id,
        "name": project.name,
        "status": project.status,
        "video_count": len(videos),
        "features_requested": project.accessibility_features,
        "target_languages": project.target_languages,
        "compliance_requirements": project.compliance_requirements,
        "deadline": project.deadline
    }
