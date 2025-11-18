from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.db.database import get_db
from app.models.models import ComplianceReport, SourceVideo, Transcription, AudioDescription
from app.schemas.schemas import ComplianceCheckCreate, ComplianceReportResponse
from app.services.compliance_service import ComplianceService
from app.services.transcription_service import TranscriptionService

router = APIRouter()


@router.post("/check", response_model=ComplianceReportResponse)
async def run_compliance_check(
    request: ComplianceCheckCreate,
    db: AsyncSession = Depends(get_db)
):
    """Run compliance check for a video"""
    # Verify video exists
    result = await db.execute(
        select(SourceVideo).where(SourceVideo.id == request.video_id)
    )
    video = result.scalar_one_or_none()

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    # Get captions if available
    caption_result = await db.execute(
        select(Transcription).where(Transcription.video_id == request.video_id)
    )
    transcription = caption_result.scalar_one_or_none()

    captions = None
    if transcription and transcription.word_timestamps:
        captions = TranscriptionService.segment_by_sentences(
            transcription.word_timestamps
        )

    # Get audio descriptions if available
    desc_result = await db.execute(
        select(AudioDescription).where(AudioDescription.video_id == request.video_id)
    )
    audio_desc = desc_result.scalar_one_or_none()

    descriptions = audio_desc.description_script if audio_desc else None

    # Run compliance check based on standard
    standard = request.standard.upper()

    if standard == "WCAG":
        check_result = await ComplianceService.check_wcag_compliance(
            request.video_id,
            captions,
            descriptions
        )
    elif standard == "FCC":
        check_result = await ComplianceService.check_fcc_compliance(
            request.video_id,
            captions
        )
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported compliance standard: {standard}"
        )

    # Generate report file
    report_path = await ComplianceService.generate_compliance_report(
        request.video_id,
        standard,
        check_result
    )

    # Save to database
    db_report = ComplianceReport(
        video_id=request.video_id,
        standard=standard,
        overall_score=check_result["overall_score"],
        issues_found=check_result["issues_found"],
        recommendations=check_result["recommendations"],
        report_file_path=report_path
    )
    db.add(db_report)
    await db.commit()
    await db.refresh(db_report)

    return db_report


@router.get("/{report_id}", response_model=ComplianceReportResponse)
async def get_compliance_report(
    report_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get compliance report by ID"""
    result = await db.execute(
        select(ComplianceReport).where(ComplianceReport.id == report_id)
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(status_code=404, detail="Compliance report not found")

    return report


@router.get("/video/{video_id}", response_model=List[ComplianceReportResponse])
async def get_video_compliance_reports(
    video_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get all compliance reports for a video"""
    result = await db.execute(
        select(ComplianceReport).where(ComplianceReport.video_id == video_id)
    )
    return result.scalars().all()


@router.get("/{report_id}/issues")
async def get_report_issues(
    report_id: int,
    severity: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Get detailed issues from a compliance report"""
    result = await db.execute(
        select(ComplianceReport).where(ComplianceReport.id == report_id)
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(status_code=404, detail="Compliance report not found")

    issues = report.issues_found or []

    # Filter by severity if specified
    if severity:
        issues = [i for i in issues if i.get("severity") == severity]

    return {
        "report_id": report_id,
        "total_issues": len(issues),
        "issues": issues
    }


@router.post("/{report_id}/issues/{issue_index}/resolve")
async def mark_issue_resolved(
    report_id: int,
    issue_index: int,
    resolution_note: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Mark a compliance issue as resolved"""
    result = await db.execute(
        select(ComplianceReport).where(ComplianceReport.id == report_id)
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(status_code=404, detail="Compliance report not found")

    issues = report.issues_found or []

    if issue_index >= len(issues):
        raise HTTPException(status_code=404, detail="Issue not found")

    # Mark issue as resolved
    issues[issue_index]["resolved"] = True
    issues[issue_index]["resolution_note"] = resolution_note

    report.issues_found = issues
    await db.commit()

    return {"message": "Issue marked as resolved"}


@router.get("/standards")
async def get_compliance_standards():
    """Get list of supported compliance standards"""
    return {
        "standards": [
            {
                "code": "WCAG",
                "name": "Web Content Accessibility Guidelines 2.1",
                "levels": ["A", "AA", "AAA"]
            },
            {
                "code": "FCC",
                "name": "FCC Caption Quality Requirements",
                "requirements": ["Accurate", "Synchronous", "Complete", "Properly Placed"]
            },
            {
                "code": "ADA",
                "name": "Americans with Disabilities Act",
                "description": "Accessibility requirements for public content"
            }
        ]
    }
