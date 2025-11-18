from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, JSON, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import enum


class ProjectStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ContentStatus(str, enum.Enum):
    DRAFT = "draft"
    REVIEWING = "reviewing"
    APPROVED = "approved"
    FINAL = "final"


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    source_language = Column(String(10), default="en")
    target_languages = Column(JSON, default=list)
    accessibility_features = Column(JSON, default=list)  # captions, audio_desc, translation, etc.
    compliance_requirements = Column(JSON, default=list)  # WCAG, FCC, ADA
    status = Column(String(50), default=ProjectStatus.PENDING)
    deadline = Column(DateTime)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    videos = relationship("SourceVideo", back_populates="project", cascade="all, delete-orphan")


class SourceVideo(Base):
    __tablename__ = "source_videos"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    storage_path = Column(String(500), nullable=False)
    duration = Column(Float)  # in seconds
    original_language = Column(String(10))
    has_existing_captions = Column(Boolean, default=False)
    audio_track_count = Column(Integer, default=1)
    resolution = Column(String(20))
    file_size = Column(Integer)  # in bytes
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    project = relationship("Project", back_populates="videos")
    transcriptions = relationship("Transcription", back_populates="video", cascade="all, delete-orphan")
    audio_descriptions = relationship("AudioDescription", back_populates="video", cascade="all, delete-orphan")
    compliance_reports = relationship("ComplianceReport", back_populates="video", cascade="all, delete-orphan")


class Transcription(Base):
    __tablename__ = "transcriptions"

    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("source_videos.id"), nullable=False)
    language = Column(String(10), nullable=False)
    full_text = Column(Text)
    word_timestamps = Column(JSON)  # [{word, start, end, confidence}]
    speaker_labels = Column(JSON)  # [{speaker_id, start, end}]
    confidence_score = Column(Float)
    status = Column(String(50), default=ContentStatus.DRAFT)
    editor_notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    video = relationship("SourceVideo", back_populates="transcriptions")
    caption_tracks = relationship("CaptionTrack", back_populates="transcription", cascade="all, delete-orphan")
    translations = relationship("Translation", back_populates="source_transcription", cascade="all, delete-orphan")


class CaptionTrack(Base):
    __tablename__ = "caption_tracks"

    id = Column(Integer, primary_key=True, index=True)
    transcription_id = Column(Integer, ForeignKey("transcriptions.id"), nullable=False)
    format = Column(String(20), nullable=False)  # SRT, VTT, SCC, TTML
    styling_config = Column(JSON)  # fonts, colors, positioning
    file_path = Column(String(500))
    platform_target = Column(String(50))  # YouTube, TikTok, etc.
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    transcription = relationship("Transcription", back_populates="caption_tracks")


class AudioDescription(Base):
    __tablename__ = "audio_descriptions"

    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("source_videos.id"), nullable=False)
    description_script = Column(JSON)  # [{text, start_time, end_time}]
    voice_config = Column(JSON)  # voice type, speed, pitch
    audio_file_path = Column(String(500))
    status = Column(String(50), default=ContentStatus.DRAFT)
    reviewer_notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    video = relationship("SourceVideo", back_populates="audio_descriptions")


class Translation(Base):
    __tablename__ = "translations"

    id = Column(Integer, primary_key=True, index=True)
    source_transcription_id = Column(Integer, ForeignKey("transcriptions.id"), nullable=False)
    target_language = Column(String(10), nullable=False)
    translated_text = Column(Text)
    translated_timestamps = Column(JSON)  # [{text, start, end}]
    translation_method = Column(String(50))  # ai, human, hybrid
    cultural_adaptations = Column(JSON)
    status = Column(String(50), default=ContentStatus.DRAFT)
    reviewer_id = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    source_transcription = relationship("Transcription", back_populates="translations")
    dubbed_audio = relationship("DubbedAudio", back_populates="translation", cascade="all, delete-orphan")


class DubbedAudio(Base):
    __tablename__ = "dubbed_audio"

    id = Column(Integer, primary_key=True, index=True)
    translation_id = Column(Integer, ForeignKey("translations.id"), nullable=False)
    voice_config = Column(JSON)
    audio_file_path = Column(String(500))
    lip_sync_score = Column(Float)
    status = Column(String(50), default=ContentStatus.DRAFT)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    translation = relationship("Translation", back_populates="dubbed_audio")


class ComplianceReport(Base):
    __tablename__ = "compliance_reports"

    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("source_videos.id"), nullable=False)
    standard = Column(String(50), nullable=False)  # WCAG, FCC, ADA
    overall_score = Column(Float)
    issues_found = Column(JSON)  # [{type, severity, description, timestamp}]
    recommendations = Column(JSON)
    report_file_path = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    video = relationship("SourceVideo", back_populates="compliance_reports")


class QualityReview(Base):
    __tablename__ = "quality_reviews"

    id = Column(Integer, primary_key=True, index=True)
    content_type = Column(String(50), nullable=False)  # caption, description, translation
    content_id = Column(Integer, nullable=False)
    reviewer_id = Column(Integer)
    accuracy_score = Column(Float)
    timing_score = Column(Float)
    issues_flagged = Column(JSON)
    corrections_made = Column(JSON)
    approval_status = Column(String(50))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
