from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# Enums
class ProjectStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ContentStatus(str, Enum):
    DRAFT = "draft"
    REVIEWING = "reviewing"
    APPROVED = "approved"
    FINAL = "final"


class CaptionFormat(str, Enum):
    SRT = "srt"
    VTT = "vtt"
    SCC = "scc"
    TTML = "ttml"


# Project Schemas
class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    source_language: str = "en"
    target_languages: List[str] = []
    accessibility_features: List[str] = []
    compliance_requirements: List[str] = []
    deadline: Optional[datetime] = None


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    target_languages: Optional[List[str]] = None
    accessibility_features: Optional[List[str]] = None
    compliance_requirements: Optional[List[str]] = None
    deadline: Optional[datetime] = None
    status: Optional[ProjectStatus] = None


class ProjectResponse(ProjectBase):
    id: int
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Video Schemas
class VideoBase(BaseModel):
    filename: str
    original_language: Optional[str] = None


class VideoUploadResponse(BaseModel):
    id: int
    filename: str
    storage_path: str
    duration: Optional[float] = None
    resolution: Optional[str] = None
    file_size: int
    created_at: datetime

    class Config:
        from_attributes = True


# Transcription Schemas
class TranscriptionCreate(BaseModel):
    video_id: int
    language: str = "en"


class WordTimestamp(BaseModel):
    word: str
    start: float
    end: float
    confidence: float


class SpeakerSegment(BaseModel):
    speaker_id: str
    start: float
    end: float


class TranscriptionUpdate(BaseModel):
    full_text: Optional[str] = None
    word_timestamps: Optional[List[Dict[str, Any]]] = None
    speaker_labels: Optional[List[Dict[str, Any]]] = None
    editor_notes: Optional[str] = None
    status: Optional[ContentStatus] = None


class TranscriptionResponse(BaseModel):
    id: int
    video_id: int
    language: str
    full_text: Optional[str] = None
    word_timestamps: Optional[List[Dict[str, Any]]] = None
    speaker_labels: Optional[List[Dict[str, Any]]] = None
    confidence_score: Optional[float] = None
    status: str
    editor_notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Caption Track Schemas
class CaptionTrackCreate(BaseModel):
    transcription_id: int
    format: CaptionFormat
    styling_config: Optional[Dict[str, Any]] = None
    platform_target: Optional[str] = None


class CaptionTrackResponse(BaseModel):
    id: int
    transcription_id: int
    format: str
    styling_config: Optional[Dict[str, Any]] = None
    file_path: Optional[str] = None
    platform_target: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Audio Description Schemas
class AudioDescriptionCreate(BaseModel):
    video_id: int


class DescriptionSegment(BaseModel):
    text: str
    start_time: float
    end_time: float


class AudioDescriptionUpdate(BaseModel):
    description_script: Optional[List[Dict[str, Any]]] = None
    voice_config: Optional[Dict[str, Any]] = None
    reviewer_notes: Optional[str] = None
    status: Optional[ContentStatus] = None


class AudioDescriptionResponse(BaseModel):
    id: int
    video_id: int
    description_script: Optional[List[Dict[str, Any]]] = None
    voice_config: Optional[Dict[str, Any]] = None
    audio_file_path: Optional[str] = None
    status: str
    reviewer_notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Translation Schemas
class TranslationCreate(BaseModel):
    source_transcription_id: int
    target_language: str
    translation_method: str = "ai"


class TranslationUpdate(BaseModel):
    translated_text: Optional[str] = None
    translated_timestamps: Optional[List[Dict[str, Any]]] = None
    cultural_adaptations: Optional[List[Dict[str, Any]]] = None
    status: Optional[ContentStatus] = None


class TranslationResponse(BaseModel):
    id: int
    source_transcription_id: int
    target_language: str
    translated_text: Optional[str] = None
    translated_timestamps: Optional[List[Dict[str, Any]]] = None
    translation_method: Optional[str] = None
    cultural_adaptations: Optional[List[Dict[str, Any]]] = None
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Compliance Schemas
class ComplianceCheckCreate(BaseModel):
    video_id: int
    standard: str  # WCAG, FCC, ADA


class ComplianceIssue(BaseModel):
    type: str
    severity: str  # error, warning, info
    description: str
    timestamp: Optional[float] = None
    element: Optional[str] = None


class ComplianceReportResponse(BaseModel):
    id: int
    video_id: int
    standard: str
    overall_score: Optional[float] = None
    issues_found: Optional[List[Dict[str, Any]]] = None
    recommendations: Optional[List[str]] = None
    report_file_path: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Quality Review Schemas
class QualityReviewCreate(BaseModel):
    content_type: str
    content_id: int
    reviewer_id: Optional[int] = None


class QualityReviewUpdate(BaseModel):
    accuracy_score: Optional[float] = None
    timing_score: Optional[float] = None
    issues_flagged: Optional[List[Dict[str, Any]]] = None
    corrections_made: Optional[List[Dict[str, Any]]] = None
    approval_status: Optional[str] = None


class QualityReviewResponse(BaseModel):
    id: int
    content_type: str
    content_id: int
    reviewer_id: Optional[int] = None
    accuracy_score: Optional[float] = None
    timing_score: Optional[float] = None
    issues_flagged: Optional[List[Dict[str, Any]]] = None
    corrections_made: Optional[List[Dict[str, Any]]] = None
    approval_status: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Export Schemas
class ExportRequest(BaseModel):
    transcription_id: int
    format: CaptionFormat
    styling: Optional[Dict[str, Any]] = None


class ExportResponse(BaseModel):
    file_path: str
    format: str
    download_url: str
