"""FitCheck Studio — Clothsy virtual try-on connector, local PIL garment compositor, and return-risk estimator."""

from __future__ import annotations

import base64
import io
import os
from dataclasses import dataclass, field
from typing import Any

import httpx
from PIL import Image, ImageDraw

GARMENT_CATALOG: dict[str, dict[str, Any]] = {
    "linen_overshirt_olive": {
        "name": "Relaxed Linen Overshirt",
        "category": "upper_body",
        "color_rgb": (96, 122, 84),
        "stretch": "none",
        "chest_cm_by_size": {"S": 96, "M": 102, "L": 108, "XL": 114},
        "pairings": ["Ecru relaxed chinos", "White heavyweight tee"],
    },
    "tailored_blazer_navy": {
        "name": "Structured Navy Blazer",
        "category": "upper_body",
        "color_rgb": (36, 55, 92),
        "stretch": "low",
        "chest_cm_by_size": {"S": 94, "M": 100, "L": 106, "XL": 112},
        "pairings": ["Charcoal pleated trousers", "Crisp poplin shirt"],
    },
    "merino_knit_terracotta": {
        "name": "Merino Crewneck Knit",
        "category": "upper_body",
        "color_rgb": (176, 88, 64),
        "stretch": "high",
        "chest_cm_by_size": {"S": 94, "M": 100, "L": 106, "XL": 112},
        "pairings": ["Indigo straight denim", "Tan suede loafers"],
    },
}


def recommend_fit_and_size(chest_cm: float, garment_id: str, fit_pref: str = "regular") -> dict[str, Any]:
    """Recommend garment size and estimate size-mismatch return risk from user chest measurement."""
    if garment_id not in GARMENT_CATALOG:
        raise KeyError(f"Unknown garment '{garment_id}'.")
    item = GARMENT_CATALOG[garment_id]
    ease = 6.0 if fit_pref == "relaxed" else (2.0 if fit_pref == "tailored" else 4.0)
    target = float(chest_cm) + ease

    sizes = item["chest_cm_by_size"]
    best_size = min(sizes.keys(), key=lambda s: abs(sizes[s] - target))
    delta = sizes[best_size] - float(chest_cm)

    if delta < 0:
        fit_note = "Tight across chest — consider sizing up for comfort."
        return_risk = "HIGH"
    elif delta <= 3 and item["stretch"] == "none":
        fit_note = "Snug non-stretch cut — size up if layering."
        return_risk = "MEDIUM"
    else:
        fit_note = "Balanced ease for intended silhouette."
        return_risk = "LOW"

    return {
        "garment": item["name"],
        "recommended_size": best_size,
        "garment_chest_cm": sizes[best_size],
        "ease_cm": round(delta, 1),
        "return_risk": return_risk,
        "fit_note": fit_note,
        "capsule_pairings": item["pairings"],
    }


def _render_local_preview_png(person_bytes: bytes, rgb: tuple[int, int, int], label: str) -> str:
    """Create a deterministic local virtual try-on composite preview when live Clothsy key is absent."""
    try:
        base = Image.open(io.BytesIO(person_bytes)).convert("RGBA")
        base.thumbnail((420, 520))
    except Exception:
        base = Image.new("RGBA", (360, 460), (24, 32, 48, 255))
        draw_bg = ImageDraw.Draw(base)
        draw_bg.ellipse((135, 45, 225, 135), fill=(214, 174, 148, 255))
        draw_bg.rounded_rectangle((105, 140, 255, 340), radius=24, fill=(71, 85, 105, 255))

    w, h = base.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    torso_box = (int(w * 0.24), int(h * 0.30), int(w * 0.76), int(h * 0.72))
    draw.rounded_rectangle(torso_box, radius=18, fill=(rgb[0], rgb[1], rgb[2], 185), outline=(255, 255, 255, 210), width=2)
    draw.text((torso_box[0] + 10, torso_box[1] + 12), label[:24], fill=(255, 255, 255, 240))

    merged = Image.alpha_composite(base, overlay).convert("RGB")
    buf = io.BytesIO()
    merged.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


@dataclass
class TryOnService:
    """Integrates Clothsy AI virtual try-on API when configured, with local PIL composite preview fallback."""

    api_key: str = field(default_factory=lambda: os.getenv("CLOTHSY_API_KEY", "").strip())
    api_url: str = field(default_factory=lambda: os.getenv("CLOTHSY_API_URL", "https://api.clothsy.ai/v1/try-on").strip())

    @property
    def mode(self) -> str:
        return "live_clothsy_api" if self.api_key else "local_composite_demo"

    async def run_tryon(
        self,
        person_bytes: bytes,
        garment_id: str,
        chest_cm: float = 98.0,
        fit_pref: str = "regular",
    ) -> dict[str, Any]:
        fit = recommend_fit_and_size(chest_cm=chest_cm, garment_id=garment_id, fit_pref=fit_pref)
        item = GARMENT_CATALOG[garment_id]

        if self.api_key and person_bytes:
            headers = {"Authorization": f"Bearer {self.api_key}"}
            files = {"person_image": ("person.png", person_bytes, "image/png")}
            data = {"garment_id": garment_id, "category": item["category"]}
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(self.api_url, headers=headers, files=files, data=data)
                resp.raise_for_status()
                body = resp.json()
            preview = body.get("result_url") or body.get("image_base64")
            source = "clothsy_api"
        else:
            preview = _render_local_preview_png(person_bytes, item["color_rgb"], item["name"])
            source = "local_pil_preview (set CLOTHSY_API_KEY for photoreal Clothsy AI try-on)"

        return {
            "mode": self.mode,
            "source": source,
            "preview_data_uri": preview,
            "fit_analysis": fit,
        }
