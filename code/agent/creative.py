"""Multimodal creative intelligence for images, carousels, and video segments."""

from __future__ import annotations

import base64
import json
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import cv2  # type: ignore
except ImportError:  # pragma: no cover
    cv2 = None

from .config import AgentConfig
from .llm_client import LLMClient, LLMError


def ms_to_mmss(ms: int) -> str:
    sec = max(0, int(round(ms / 1000.0)))
    m, s = divmod(sec, 60)
    return f"{m:02d}:{s:02d}"


def format_video_segments(segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Enrich raw video_segment_metrics rows with formatted MM:SS–MM:SS bounds and rates."""
    enriched: List[Dict[str, Any]] = []
    for seg in segments:
        start_ms = int(seg["segment_start_ms"])
        end_ms = int(seg["segment_end_ms"])
        p_start = int(seg["playbacks_at_start"])
        p_end = int(seg["playbacks_at_end"])
        cta = seg.get("cta_clicks")
        retention_pct = round(100.0 * p_end / p_start, 2) if p_start > 0 else None
        dropoff_pct = round(100.0 * (p_start - p_end) / p_start, 2) if p_start > 0 else None
        cta_rate_pct = (
            round(100.0 * int(cta) / p_start, 2) if (cta is not None and p_start > 0) else None
        )
        enriched.append(
            {
                "segment_report_id": seg["segment_report_id"],
                "delivery_id": seg["delivery_id"],
                "timestamp_range": f"{ms_to_mmss(start_ms)}–{ms_to_mmss(end_ms)}",
                "segment_start_ms": start_ms,
                "segment_end_ms": end_ms,
                "playbacks_at_start": p_start,
                "playbacks_at_end": p_end,
                "retention_pct": retention_pct,
                "dropoff_pct": dropoff_pct,
                "cta_clicks": cta,
                "cta_rate_pct": cta_rate_pct,
                "reported_on": seg["reported_on"],
            }
        )
    return enriched


class CreativeInspector:
    """Thread-safe, disk-cached multimodal creative analyzer."""

    def __init__(
        self, config: AgentConfig, dataset_dir: Path, llm_client: Optional[LLMClient]
    ) -> None:
        self.config = config
        self.dataset_dir = Path(dataset_dir)
        self.llm_client = llm_client
        self.cache_path = config.cache_dir / "vision_cache.json"
        self._lock = threading.Lock()
        self._cache: Dict[str, Any] = self._load_cache()

    def _load_cache(self) -> Dict[str, Any]:
        if self.cache_path.exists():
            try:
                return json.loads(self.cache_path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_cache(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.cache_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._cache, indent=2), encoding="utf-8")
        tmp.replace(self.cache_path)

    @staticmethod
    def _encode_image_b64(img_bytes: bytes) -> str:
        return "data:image/jpeg;base64," + base64.b64encode(img_bytes).decode("ascii")

    @staticmethod
    def _extract_video_frames(
        video_path: Path, timestamps_ms: Optional[List[int]] = None
    ) -> List[Dict[str, Any]]:
        if cv2 is None or not video_path.exists():
            return []
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            return []
        try:
            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
            duration_ms = int((frame_count / fps) * 1000) if frame_count > 0 else 0
            if timestamps_ms:
                targets = sorted(set(timestamps_ms))
            else:
                if duration_ms > 0:
                    targets = [
                        0,
                        min(3000, duration_ms // 4),
                        duration_ms // 2,
                        max(0, (3 * duration_ms) // 4),
                    ]
                else:
                    targets = [0, 3000, 6000]
            frames: List[Dict[str, Any]] = []
            for ts in targets[:6]:
                cap.set(cv2.CAP_PROP_POS_MSEC, float(ts))
                ok, frame = cap.read()
                if not ok or frame is None:
                    continue
                h, w = frame.shape[:2]
                max_dim = 640
                if max(h, w) > max_dim:
                    scale = max_dim / max(h, w)
                    frame = cv2.resize(frame, (int(w * scale), int(h * scale)))
                ok2, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                if ok2:
                    frames.append(
                        {
                            "timestamp_ms": ts,
                            "timestamp": ms_to_mmss(ts),
                            "b64_url": CreativeInspector._encode_image_b64(buf.tobytes()),
                        }
                    )
            return frames
        finally:
            cap.release()

    def inspect_ad_media(
        self,
        ad: Dict[str, Any],
        target_timestamps_ms: Optional[List[int]] = None,
        focus_question: str = "",
    ) -> Dict[str, Any]:
        """Inspect image/carousel/video frames for an ad with persistent disk caching."""
        rel_paths: List[str] = ad.get("media_paths") or []
        if not rel_paths:
            return {
                "ad_id": ad["ad_id"],
                "status": "text_only",
                "ad_copy": ad.get("ad_copy"),
                "cta": ad.get("cta"),
                "visual_summary": "Text-only ad with no attached image or video file.",
            }

        ts_key = ",".join(str(t) for t in sorted(target_timestamps_ms or []))
        cache_key = f"{ad['ad_id']}|{'|'.join(rel_paths)}|{ts_key}"
        with self._lock:
            if cache_key in self._cache:
                return self._cache[cache_key]

        content_parts: List[Dict[str, Any]] = [
            {
                "type": "text",
                "text": (
                    f"Inspect the creative asset(s) for ad {ad['ad_id']} ({ad.get('brand', '')}). "
                    f"Ad copy: {ad.get('ad_copy') or 'None'}. CTA: {ad.get('cta') or 'None'}. "
                    f"{('Focus: ' + focus_question) if focus_question else ''}\n"
                    "Describe concisely and strictly what is literally visible: "
                    "(1) exact on-screen text / headlines / prices / language, "
                    "(2) product, people, setting, and visual demonstration, "
                    "(3) if video frames with timestamps are provided, what appears at each timestamp, "
                    "(4) any mismatch with copy or market/language."
                ),
            }
        ]

        attached_files: List[str] = []
        missing_files: List[str] = []

        for rp in rel_paths[:6]:
            full_path = self.dataset_dir / rp
            if not full_path.exists():
                missing_files.append(rp)
                continue
            ext = full_path.suffix.lower()
            if ext in (".jpg", ".jpeg", ".png", ".webp"):
                img_bytes = full_path.read_bytes()
                content_parts.append(
                    {"type": "text", "text": f"Image file: {rp}"}
                )
                content_parts.append(
                    {"type": "image_url", "image_url": {"url": self._encode_image_b64(img_bytes)}}
                )
                attached_files.append(rp)
            elif ext in (".mp4", ".mov", ".webm"):
                frames = self._extract_video_frames(full_path, target_timestamps_ms)
                if frames:
                    attached_files.append(rp)
                    for fr in frames:
                        content_parts.append(
                            {
                                "type": "text",
                                "text": f"Video {rp} frame at {fr['timestamp']} ({fr['timestamp_ms']}ms):",
                            }
                        )
                        content_parts.append(
                            {"type": "image_url", "image_url": {"url": fr["b64_url"]}}
                        )
                else:
                    missing_files.append(f"{rp} (frame extraction unavailable)")

        if not attached_files:
            result = {
                "ad_id": ad["ad_id"],
                "status": "media_missing",
                "ad_copy": ad.get("ad_copy"),
                "cta": ad.get("cta"),
                "missing_files": missing_files,
                "visual_summary": "Referenced media files were missing or unreadable on disk.",
            }
            return result

        if self.llm_client is None:
            return {
                "ad_id": ad["ad_id"],
                "status": "llm_unconfigured",
                "attached_files": attached_files,
                "missing_files": missing_files,
                "visual_summary": "Vision client not configured; inspect text and segment metrics only.",
            }

        try:
            resp = self.llm_client.chat_completion(
                messages=[{"role": "user", "content": content_parts}],
                model=self.config.vision_model,
                max_tokens=max(2048, self.config.max_tokens),
                temperature=0.0,
            )
            summary = resp["content"].strip()
            result = {
                "ad_id": ad["ad_id"],
                "status": "inspected",
                "attached_files": attached_files,
                "missing_files": missing_files,
                "ad_copy": ad.get("ad_copy"),
                "cta": ad.get("cta"),
                "visual_summary": summary,
            }
            with self._lock:
                self._cache[cache_key] = result
                self._save_cache()
            return result
        except LLMError as exc:
            return {
                "ad_id": ad["ad_id"],
                "status": "vision_error",
                "attached_files": attached_files,
                "missing_files": missing_files,
                "error": str(exc),
                "visual_summary": f"Vision inspection failed: {exc}",
            }
