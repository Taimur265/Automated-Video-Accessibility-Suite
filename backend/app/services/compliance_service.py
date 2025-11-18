from typing import List, Dict, Any, Optional
import json
import os
from datetime import datetime
from app.core.config import settings


class ComplianceService:
    """Service for checking accessibility compliance"""

    # WCAG 2.1 Guidelines for captions and audio descriptions
    WCAG_RULES = {
        "1.2.1": {
            "name": "Audio-only and Video-only (Prerecorded)",
            "level": "A",
            "description": "Provide alternatives for time-based media"
        },
        "1.2.2": {
            "name": "Captions (Prerecorded)",
            "level": "A",
            "description": "Captions are provided for all prerecorded audio"
        },
        "1.2.3": {
            "name": "Audio Description or Media Alternative",
            "level": "A",
            "description": "Alternative for time-based media provided"
        },
        "1.2.4": {
            "name": "Captions (Live)",
            "level": "AA",
            "description": "Captions provided for live audio"
        },
        "1.2.5": {
            "name": "Audio Description (Prerecorded)",
            "level": "AA",
            "description": "Audio description provided for prerecorded video"
        },
        "1.4.3": {
            "name": "Contrast (Minimum)",
            "level": "AA",
            "description": "Text has contrast ratio of at least 4.5:1"
        },
        "1.4.6": {
            "name": "Contrast (Enhanced)",
            "level": "AAA",
            "description": "Text has contrast ratio of at least 7:1"
        }
    }

    @staticmethod
    async def check_wcag_compliance(
        video_id: int,
        captions: Optional[List[Dict]] = None,
        audio_descriptions: Optional[List[Dict]] = None,
        caption_styling: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Check WCAG compliance for video accessibility

        Args:
            video_id: Video ID
            captions: Caption segments
            audio_descriptions: Audio description segments
            caption_styling: Caption styling configuration

        Returns:
            Compliance report with score and issues
        """
        issues = []
        passed_checks = 0
        total_checks = 0

        # Check 1.2.2 - Captions present
        total_checks += 1
        if captions and len(captions) > 0:
            passed_checks += 1
        else:
            issues.append({
                "guideline": "1.2.2",
                "severity": "error",
                "description": "No captions provided for video content",
                "recommendation": "Add captions to make audio content accessible"
            })

        # Check caption quality if present
        if captions:
            caption_issues = ComplianceService._check_caption_quality(captions)
            issues.extend(caption_issues)
            total_checks += len(caption_issues)

        # Check 1.2.5 - Audio descriptions
        total_checks += 1
        if audio_descriptions and len(audio_descriptions) > 0:
            passed_checks += 1
        else:
            issues.append({
                "guideline": "1.2.5",
                "severity": "warning",
                "description": "No audio descriptions provided",
                "recommendation": "Add audio descriptions for visual content"
            })

        # Check 1.4.3 - Contrast
        if caption_styling:
            total_checks += 1
            contrast_ok = ComplianceService._check_contrast(
                caption_styling.get("color", "white"),
                caption_styling.get("background", "black")
            )
            if contrast_ok:
                passed_checks += 1
            else:
                issues.append({
                    "guideline": "1.4.3",
                    "severity": "error",
                    "description": "Caption text contrast ratio below 4.5:1",
                    "recommendation": "Increase contrast between text and background"
                })

        # Calculate score
        score = (passed_checks / total_checks * 100) if total_checks > 0 else 0

        return {
            "standard": "WCAG 2.1",
            "overall_score": round(score, 1),
            "issues_found": issues,
            "passed_checks": passed_checks,
            "total_checks": total_checks,
            "recommendations": ComplianceService._generate_recommendations(issues)
        }

    @staticmethod
    def _check_caption_quality(captions: List[Dict]) -> List[Dict]:
        """Check caption quality issues"""
        issues = []

        for i, caption in enumerate(captions):
            # Check duration
            duration = caption.get("end", 0) - caption.get("start", 0)

            # Too short
            if duration < 1.0:
                issues.append({
                    "guideline": "caption_timing",
                    "severity": "warning",
                    "description": f"Caption {i+1} is too short ({duration:.1f}s)",
                    "timestamp": caption.get("start"),
                    "recommendation": "Minimum caption duration should be 1 second"
                })

            # Too long
            if duration > 7.0:
                issues.append({
                    "guideline": "caption_timing",
                    "severity": "warning",
                    "description": f"Caption {i+1} is too long ({duration:.1f}s)",
                    "timestamp": caption.get("start"),
                    "recommendation": "Maximum caption duration should be 7 seconds"
                })

            # Check text length
            text = caption.get("text", "")
            if len(text) > 84:  # Two lines of 42 characters
                issues.append({
                    "guideline": "caption_length",
                    "severity": "warning",
                    "description": f"Caption {i+1} exceeds recommended length",
                    "timestamp": caption.get("start"),
                    "recommendation": "Keep captions under 84 characters (2 lines)"
                })

            # Check reading speed (words per minute)
            word_count = len(text.split())
            wpm = (word_count / duration) * 60 if duration > 0 else 0
            if wpm > 160:
                issues.append({
                    "guideline": "reading_speed",
                    "severity": "warning",
                    "description": f"Caption {i+1} reading speed too fast ({wpm:.0f} WPM)",
                    "timestamp": caption.get("start"),
                    "recommendation": "Keep reading speed under 160 words per minute"
                })

        return issues

    @staticmethod
    def _check_contrast(foreground: str, background: str) -> bool:
        """
        Check if color contrast meets WCAG requirements

        Simplified version - real implementation would calculate
        actual luminance ratio
        """
        # High contrast combinations
        high_contrast_pairs = [
            ("white", "black"), ("black", "white"),
            ("yellow", "black"), ("black", "yellow"),
            ("white", "blue"), ("blue", "white"),
        ]

        fg = foreground.lower()
        bg = background.lower()

        return (fg, bg) in high_contrast_pairs or (bg, fg) in high_contrast_pairs

    @staticmethod
    def _generate_recommendations(issues: List[Dict]) -> List[str]:
        """Generate prioritized recommendations based on issues"""
        recommendations = []

        # Count issue types
        error_count = sum(1 for i in issues if i["severity"] == "error")
        warning_count = sum(1 for i in issues if i["severity"] == "warning")

        if error_count > 0:
            recommendations.append(
                f"Address {error_count} critical issue(s) to meet basic compliance"
            )

        if warning_count > 0:
            recommendations.append(
                f"Review {warning_count} warning(s) to improve accessibility quality"
            )

        # Specific recommendations based on guidelines
        guideline_issues = set(i["guideline"] for i in issues)

        if "1.2.2" in guideline_issues:
            recommendations.append("Prioritize adding captions - required for WCAG A compliance")

        if "1.2.5" in guideline_issues:
            recommendations.append("Add audio descriptions for WCAG AA compliance")

        if "reading_speed" in guideline_issues:
            recommendations.append("Reduce caption duration or split long captions")

        return recommendations

    @staticmethod
    async def check_fcc_compliance(
        video_id: int,
        captions: Optional[List[Dict]] = None
    ) -> Dict[str, Any]:
        """
        Check FCC caption quality requirements

        FCC requires:
        - Accurate (reflects dialogue and sounds)
        - Synchronous (within 3 seconds)
        - Complete (runs from beginning to end)
        - Properly placed (not obscuring important content)
        """
        issues = []

        if not captions:
            return {
                "standard": "FCC",
                "overall_score": 0,
                "issues_found": [{
                    "type": "completeness",
                    "severity": "error",
                    "description": "No captions provided"
                }],
                "recommendations": ["Add captions to comply with FCC requirements"]
            }

        # Check completeness
        # Would need video duration to fully check this

        # Check synchronization (simplified - would need audio comparison)
        sync_issues = []
        for i, caption in enumerate(captions):
            if caption.get("sync_offset", 0) > 3.0:
                sync_issues.append({
                    "type": "synchronization",
                    "severity": "error",
                    "description": f"Caption {i+1} out of sync by more than 3 seconds",
                    "timestamp": caption.get("start")
                })

        issues.extend(sync_issues)

        score = 100 - (len(issues) * 10)
        score = max(0, score)

        return {
            "standard": "FCC",
            "overall_score": score,
            "issues_found": issues,
            "recommendations": ComplianceService._generate_recommendations(issues)
        }

    @staticmethod
    async def check_flashing_content(video_path: str) -> Dict[str, Any]:
        """
        Check for potentially seizure-inducing flashing content

        WCAG 2.3.1: Content should not flash more than 3 times per second
        """
        # This would require video analysis - placeholder implementation
        return {
            "check": "flashing_content",
            "status": "requires_analysis",
            "description": "Video analysis required to detect flashing content",
            "recommendation": "Use video analysis tools to check for flashing > 3Hz"
        }

    @staticmethod
    async def generate_compliance_report(
        video_id: int,
        standard: str,
        check_result: Dict[str, Any]
    ) -> str:
        """
        Generate a compliance report file

        Args:
            video_id: Video ID
            standard: Compliance standard checked
            check_result: Results from compliance check

        Returns:
            Path to generated report file
        """
        # Create output directory
        output_dir = os.path.join(settings.PROCESSED_DIR, "compliance_reports")
        os.makedirs(output_dir, exist_ok=True)

        # Generate report
        report = {
            "video_id": video_id,
            "standard": standard,
            "generated_at": datetime.utcnow().isoformat(),
            "overall_score": check_result.get("overall_score", 0),
            "passed": check_result.get("overall_score", 0) >= 80,
            "issues": check_result.get("issues_found", []),
            "recommendations": check_result.get("recommendations", []),
            "detailed_results": check_result
        }

        # Save report
        report_path = os.path.join(
            output_dir,
            f"compliance_{video_id}_{standard.lower()}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.json"
        )

        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)

        return report_path
