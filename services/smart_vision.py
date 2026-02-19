"""
Smart Vision Mode Service.

Hybrydowy model: continuous audio + triggered video streaming.
Optymalizacja kosztów przez inteligentne triggery i adaptive quality.
"""

import base64
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMS
# =============================================================================

class CameraMode(str, Enum):
    """Camera quality modes with different cost/quality trade-offs."""
    CONTEXT = "context"        # 240p, cheap context frames ($0.001/frame)
    ANALYSIS = "analysis"      # 720p, defect analysis ($0.008/frame)
    OCR = "ocr"               # 1080p, parameter extraction ($0.012/frame)


class TriggerType(str, Enum):
    """Types of camera activation triggers."""
    VOICE_COMMAND = "voice_command"
    MOTION_DETECTION = "motion_detection"
    SCHEDULED = "scheduled"
    TROUBLESHOOTING = "troubleshooting"
    MANUAL = "manual"


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class CameraActivation:
    """Camera activation command."""
    enabled: bool
    mode: CameraMode
    duration_seconds: int
    trigger_type: TriggerType
    prompt: Optional[str] = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()

    @property
    def expires_at(self) -> datetime:
        """When this activation expires."""
        return self.timestamp + timedelta(seconds=self.duration_seconds)

    def is_expired(self) -> bool:
        """Check if activation has expired."""
        return datetime.utcnow() > self.expires_at


@dataclass
class VisionAnalysisResult:
    """Result from Claude Vision API analysis."""
    success: bool
    image_type: str
    confidence: float
    parameters_detected: Dict[str, Any]
    defect_detected: Optional[str] = None
    recommendations: List[str] = None
    raw_response: Optional[str] = None
    processing_time_ms: int = 0

    def __post_init__(self):
        if self.recommendations is None:
            self.recommendations = []


# =============================================================================
# SMART VISION SERVICE
# =============================================================================

class SmartVisionMode:
    """
    Inteligentne video streaming z AI triggerami.

    Łączy continuous audio (Deepgram STT) z triggered video (Claude Vision).
    Optymalizuje koszty przez:
    - Voice command detection
    - Motion-based activation
    - Adaptive quality modes
    - Time-limited sessions
    """

    # Voice trigger keywords (Polish)
    VOICE_TRIGGERS = [
        r'\bzobaczy?[ćć]?\b',      # zobacz, zobaczy, zobaczę
        r'\bpokaż\b',              # pokaż
        r'\bpokażę\b',             # pokażę
        r'\bspójrz\b',             # spójrz
        r'\bzdjęcie\b',            # zdjęcie
        r'\bkamer[aąę]\b',         # kamera, kamerą, kamerę
        r'\bsfotografuj\b',        # sfotografuj
        r'\bnagrywaj\b',           # nagrywaj
    ]

    # Troubleshooting auto-trigger keywords
    TROUBLESHOOTING_TRIGGERS = [
        r'\bdefekt\b',
        r'\bwad[aąę]\b',
        r'\bproblem\b',
        r'\bbłąd\b',
        r'\bzapadnięci[aąę]\b',
        r'\bpęcherz\b',
        r'\bkrótki wtrysk\b',
    ]

    def __init__(self):
        self._active_sessions: Dict[str, CameraActivation] = {}
        self._last_context_frame: Dict[str, datetime] = {}
        self._voice_service = None
        self._vision_service = None

    # =========================================================================
    # TRIGGER DETECTION
    # =========================================================================

    def detect_voice_trigger(
        self,
        transcript: str,
        session_id: str,
        is_troubleshooting: bool = False
    ) -> Optional[CameraActivation]:
        """
        Detect if transcript contains camera trigger keywords.

        Args:
            transcript: User's speech transcript
            session_id: Current session ID
            is_troubleshooting: Whether in troubleshooting mode

        Returns:
            CameraActivation if trigger detected, None otherwise
        """
        transcript_lower = transcript.lower()

        # Check voice command triggers
        for pattern in self.VOICE_TRIGGERS:
            if re.search(pattern, transcript_lower):
                logger.info(
                    f"[{session_id}] Voice trigger detected: {pattern} "
                    f"in '{transcript[:50]}...'"
                )

                # Determine mode based on context
                mode = self._infer_camera_mode(transcript_lower)

                return CameraActivation(
                    enabled=True,
                    mode=mode,
                    duration_seconds=30,
                    trigger_type=TriggerType.VOICE_COMMAND,
                    prompt=self._generate_camera_prompt(mode)
                )

        # Check troubleshooting auto-triggers
        if is_troubleshooting:
            for pattern in self.TROUBLESHOOTING_TRIGGERS:
                if re.search(pattern, transcript_lower):
                    logger.info(
                        f"[{session_id}] Troubleshooting trigger detected: "
                        f"{pattern}"
                    )

                    return CameraActivation(
                        enabled=True,
                        mode=CameraMode.ANALYSIS,
                        duration_seconds=45,
                        trigger_type=TriggerType.TROUBLESHOOTING,
                        prompt="Pokaż mi detal z defektem"
                    )

        return None

    def _infer_camera_mode(self, transcript: str) -> CameraMode:
        """Infer appropriate camera mode from transcript context."""

        # OCR mode for machine panels
        if any(word in transcript for word in [
            'panel', 'ekran', 'maszyn', 'parametr', 'ustawieni',
            'ciśnienie', 'temperatura', 'prędkość'
        ]):
            return CameraMode.OCR

        # Analysis mode for defects
        if any(word in transcript for word in [
            'defekt', 'wad', 'problem', 'błąd', 'detal', 'część'
        ]):
            return CameraMode.ANALYSIS

        # Default: context mode
        return CameraMode.CONTEXT

    def _generate_camera_prompt(self, mode: CameraMode) -> str:
        """Generate user prompt based on camera mode."""

        prompts = {
            CameraMode.CONTEXT: "Skieruj tablet w stronę maszyny",
            CameraMode.ANALYSIS: "Pokaż mi detal - skup się na obszarze z defektem",
            CameraMode.OCR: "Pokaż mi panel maszyny - upewnij się że parametry są czytelne"
        }

        return prompts.get(mode, "Pokaż mi co chcesz żebym zobaczył")

    # =========================================================================
    # SESSION MANAGEMENT
    # =========================================================================

    def activate_camera(
        self,
        session_id: str,
        activation: CameraActivation
    ) -> None:
        """
        Activate camera for session.

        Args:
            session_id: Session ID
            activation: Camera activation settings
        """
        self._active_sessions[session_id] = activation

        logger.info(
            f"[{session_id}] Camera activated: mode={activation.mode.value}, "
            f"duration={activation.duration_seconds}s, "
            f"trigger={activation.trigger_type.value}"
        )

    def is_camera_active(self, session_id: str) -> bool:
        """Check if camera is currently active for session."""

        activation = self._active_sessions.get(session_id)

        if not activation:
            return False

        if activation.is_expired():
            # Clean up expired activation
            del self._active_sessions[session_id]
            logger.info(f"[{session_id}] Camera activation expired")
            return False

        return True

    def get_active_camera_mode(self, session_id: str) -> Optional[CameraMode]:
        """Get current camera mode for session."""

        if not self.is_camera_active(session_id):
            return None

        return self._active_sessions[session_id].mode

    def deactivate_camera(self, session_id: str) -> None:
        """Manually deactivate camera for session."""

        if session_id in self._active_sessions:
            del self._active_sessions[session_id]
            logger.info(f"[{session_id}] Camera deactivated manually")

    # =========================================================================
    # SCHEDULED CONTEXT FRAMES
    # =========================================================================

    def should_capture_context_frame(
        self,
        session_id: str,
        interval_seconds: int = 30
    ) -> bool:
        """
        Check if it's time for scheduled context frame.

        Low-quality frames for ambient awareness.

        Args:
            session_id: Session ID
            interval_seconds: Interval between context frames

        Returns:
            True if context frame should be captured
        """
        last_capture = self._last_context_frame.get(session_id)

        if not last_capture:
            return True

        elapsed = (datetime.utcnow() - last_capture).total_seconds()

        return elapsed >= interval_seconds

    def mark_context_frame_captured(self, session_id: str) -> None:
        """Mark that context frame was captured."""
        self._last_context_frame[session_id] = datetime.utcnow()

    # =========================================================================
    # VISION ANALYSIS
    # =========================================================================

    async def analyze_frame(
        self,
        frame_base64: str,
        mode: CameraMode,
        session_id: str,
        context: Optional[Dict[str, Any]] = None
    ) -> VisionAnalysisResult:
        """
        Analyze video frame with Claude Vision API.

        Args:
            frame_base64: Base64-encoded image frame
            mode: Camera mode (determines analysis depth)
            session_id: Session ID
            context: Additional context (material, parameters, etc.)

        Returns:
            VisionAnalysisResult with analysis results
        """
        start_time = datetime.utcnow()

        try:
            # Lazy load vision service
            if self._vision_service is None:
                from argus.services.vision import get_vision_service
                self._vision_service = get_vision_service()

            # Decode image
            image_bytes = base64.b64decode(frame_base64)

            # Determine analysis type based on mode
            analysis_type = {
                CameraMode.CONTEXT: "quick_context",
                CameraMode.ANALYSIS: "defect",
                CameraMode.OCR: "machine_screen"
            }.get(mode, "auto")

            # Call Claude Vision API
            vision_result = await self._vision_service.analyze_image(
                image_data=image_bytes,
                mime_type="image/jpeg",
                context=context or {},
                analysis_type=analysis_type
            )

            processing_time = int(
                (datetime.utcnow() - start_time).total_seconds() * 1000
            )

            logger.info(
                f"[{session_id}] Vision analysis complete: "
                f"mode={mode.value}, time={processing_time}ms, "
                f"confidence={vision_result.confidence}"
            )

            return VisionAnalysisResult(
                success=True,
                image_type=vision_result.image_type.value,
                confidence=vision_result.confidence,
                parameters_detected=vision_result.parameters_detected,
                defect_detected=vision_result.defect_detected,
                recommendations=vision_result.recommendations,
                raw_response=vision_result.raw_response,
                processing_time_ms=processing_time
            )

        except Exception as e:
            logger.exception(f"[{session_id}] Vision analysis error: {e}")

            processing_time = int(
                (datetime.utcnow() - start_time).total_seconds() * 1000
            )

            return VisionAnalysisResult(
                success=False,
                image_type="error",
                confidence=0.0,
                parameters_detected={},
                raw_response=str(e),
                processing_time_ms=processing_time
            )

    # =========================================================================
    # COST ESTIMATION
    # =========================================================================

    @staticmethod
    def estimate_daily_cost(
        context_frames_per_day: int = 960,      # Every 30s for 8h
        analysis_frames_per_day: int = 40,      # ~5 defects/day
        ocr_frames_per_day: int = 20            # ~2-3 panels/day
    ) -> Dict[str, float]:
        """
        Estimate daily Vision API costs.

        Returns:
            Dict with cost breakdown
        """

        costs = {
            "context": context_frames_per_day * 0.001,
            "analysis": analysis_frames_per_day * 0.008,
            "ocr": ocr_frames_per_day * 0.012
        }

        costs["total"] = sum(costs.values())

        return costs


# =============================================================================
# SERVICE INSTANCE
# =============================================================================

_smart_vision_service: Optional[SmartVisionMode] = None


def get_smart_vision_service() -> SmartVisionMode:
    """Get singleton SmartVisionMode service instance."""
    global _smart_vision_service

    if _smart_vision_service is None:
        _smart_vision_service = SmartVisionMode()

    return _smart_vision_service
