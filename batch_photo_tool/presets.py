"""Built-in color presets for common photography looks."""

from __future__ import annotations

from .models import ColorPreset


_PRESETS = {
    "自然增强": ColorPreset("自然增强", exposure=0.08, contrast=1.08, saturation=1.08, sharpness=1.08),
    "暖色人像": ColorPreset("暖色人像", exposure=0.10, contrast=1.03, saturation=1.10, warmth=0.12, tint=0.03, sharpness=1.02),
    "冷调城市": ColorPreset("冷调城市", exposure=0.02, contrast=1.15, saturation=0.95, warmth=-0.12, tint=0.02, sharpness=1.12),
    "高对比风光": ColorPreset("高对比风光", exposure=0.05, contrast=1.24, saturation=1.18, sharpness=1.18),
    "柔和日系": ColorPreset("柔和日系", exposure=0.16, contrast=0.92, saturation=0.88, warmth=0.08, tint=0.04, sharpness=0.96),
    "黑白纪实": ColorPreset("黑白纪实", exposure=0.02, contrast=1.22, saturation=1.0, sharpness=1.10, grayscale=True),
}


def list_presets() -> list[ColorPreset]:
    """Return all built-in presets in display order."""

    return list(_PRESETS.values())


def get_preset(name: str) -> ColorPreset:
    """Return the named preset, falling back to natural enhancement."""

    return _PRESETS.get(name, _PRESETS["自然增强"])

