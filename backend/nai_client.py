import base64
import io
import logging
import math
import random
import time
from dataclasses import dataclass
from typing import Any, Optional

from PIL import Image
from PIL.PngImagePlugin import PngInfo

from novelai import AsyncNovelAI
from novelai._utils import converter as _nai_converter
from novelai.constants.models import (
    V3,
    V3_FURRY,
    V4_5_CURATED,
    V4_5_FULL,
    V4_CURATED,
    V4_FULL,
    V5_CURATED,
    V5_FULL,
    V5_FULL_MEDIUM,
)
from novelai.constants.negative_prompts import UNDESIRED_CONTENT_PRESETS
from novelai.types import (
    Character,
    CharacterReference,
    ControlNet,
    ControlNetImage,
    GenerateImageParams,
    I2iParams,
    SuggestTagsParams,
)
from novelai.types.api.image import ImageParameters
from novelai.utils.anlas import (
    calculate_anlas,
    calculate_anlas_from_params,
    calculate_augment_anlas,
)

logger = logging.getLogger(__name__)


# Patch older novelai-sdk (<0.16) where uc_preset="none" mapped to 4.
def _patch_uc_preset_none() -> None:
    original = getattr(_nai_converter, "_map_uc_preset_to_int", None)
    if original is None or getattr(original, "_patched", False):
        return

    def mapped(uc_preset):
        return 3 if uc_preset == "none" else original(uc_preset)

    mapped._patched = True
    _nai_converter._map_uc_preset_to_int = mapped


_patch_uc_preset_none()

MODEL_ALIASES = {
    "nai-diffusion-3-furry": V3_FURRY,
    "nai-diffusion-furry-3": V3_FURRY,
    "nai-diffusion-4-curated": V4_CURATED,
    "nai-diffusion-4-curated-preview": V4_CURATED,
}

MODEL_CATALOG: list[dict[str, Any]] = [
    {
        "id": V5_FULL,
        "name": "NAI Diffusion V5 Full",
        "family": "v5",
        "vip_only": True,
        "supports_characters": True,
        "supports_free_coords": True,
        "supports_char_ref": True,
        "supports_vibe": False,
        "supports_straight_alpha": True,
        "default_scale": 5.0,
        "badge": "VIP · V5",
    },
    {
        "id": V5_FULL_MEDIUM,
        "name": "NAI Diffusion V5 Full Medium",
        "family": "v5",
        "vip_only": True,
        "supports_characters": True,
        "supports_free_coords": True,
        "supports_char_ref": True,
        "supports_vibe": False,
        "supports_straight_alpha": True,
        "fixed_steps": 14,
        "default_scale": 5.0,
        "badge": "VIP · V5 Fast",
    },
    {
        "id": V5_CURATED,
        "name": "NAI Diffusion V5 Curated",
        "family": "v5",
        "vip_only": True,
        "supports_characters": True,
        "supports_free_coords": True,
        "supports_char_ref": True,
        "supports_vibe": False,
        "supports_straight_alpha": True,
        "default_scale": 5.0,
        "badge": "VIP · V5",
    },
    {
        "id": V4_5_FULL,
        "name": "NAI Diffusion V4.5 Full",
        "family": "v4.5",
        "vip_only": False,
        "supports_characters": True,
        "supports_free_coords": False,
        "supports_char_ref": True,
        "supports_vibe": True,
        "supports_straight_alpha": False,
        "default_scale": 5.5,
        "badge": "V4.5",
    },
    {
        "id": V4_5_CURATED,
        "name": "NAI Diffusion V4.5 Curated",
        "family": "v4.5",
        "vip_only": False,
        "supports_characters": True,
        "supports_free_coords": False,
        "supports_char_ref": True,
        "supports_vibe": True,
        "supports_straight_alpha": False,
        "default_scale": 5.5,
        "badge": "V4.5",
    },
    {
        "id": V4_FULL,
        "name": "NAI Diffusion V4 Full",
        "family": "v4",
        "vip_only": False,
        "supports_characters": True,
        "supports_free_coords": False,
        "supports_char_ref": False,
        "supports_vibe": True,
        "supports_straight_alpha": False,
        "default_scale": 6.0,
        "badge": "V4",
    },
    {
        "id": V4_CURATED,
        "name": "NAI Diffusion V4 Curated",
        "family": "v4",
        "vip_only": False,
        "supports_characters": True,
        "supports_free_coords": False,
        "supports_char_ref": False,
        "supports_vibe": True,
        "supports_straight_alpha": False,
        "default_scale": 6.0,
        "badge": "V4",
    },
    {
        "id": V3,
        "name": "NAI Diffusion V3",
        "family": "v3",
        "vip_only": False,
        "supports_characters": False,
        "supports_free_coords": False,
        "supports_char_ref": False,
        "supports_vibe": True,
        "supports_straight_alpha": False,
        "default_scale": 6.0,
        "badge": "V3",
    },
    {
        "id": V3_FURRY,
        "name": "NAI Diffusion Furry V3",
        "family": "v3",
        "vip_only": False,
        "supports_characters": False,
        "supports_free_coords": False,
        "supports_char_ref": False,
        "supports_vibe": True,
        "supports_straight_alpha": False,
        "default_scale": 6.0,
        "badge": "V3",
    },
]

MODELS = {m["id"]: m["name"] for m in MODEL_CATALOG}
MODEL_MAP = {m["id"]: m for m in MODEL_CATALOG}

SAMPLERS = [
    "k_euler_ancestral",
    "k_euler",
    "k_dpmpp_2s_ancestral",
    "k_dpmpp_2m",
    "k_dpmpp_sde",
    "k_dpm_2",
    "k_dpm_2_ancestral",
    "ddim",
]

NOISE_SCHEDULES = ["karras", "exponential", "polyexponential"]

UC_PRESETS = [
    {"id": "strong", "label": "Heavy"},
    {"id": "light", "label": "Light"},
    {"id": "human_focus", "label": "Human Focus"},
    {"id": "furry_focus", "label": "Furry Focus"},
    {"id": "none", "label": "None"},
]

RESOLUTIONS = [
    {"label": "Normal Portrait", "group": "Normal (Opus Free)", "width": 832, "height": 1216, "free": True},
    {"label": "Normal Landscape", "group": "Normal (Opus Free)", "width": 1216, "height": 832, "free": True},
    {"label": "Normal Square", "group": "Normal (Opus Free)", "width": 1024, "height": 1024, "free": True},
    {"label": "Tall Portrait", "group": "Normal (Opus Free)", "width": 768, "height": 1344, "free": True},
    {"label": "Wide Landscape", "group": "Normal (Opus Free)", "width": 1344, "height": 768, "free": True},
    {"label": "Classic Portrait", "group": "Normal (Opus Free)", "width": 896, "height": 1152, "free": True},
    {"label": "Classic Landscape", "group": "Normal (Opus Free)", "width": 1152, "height": 896, "free": True},
    {"label": "Large Portrait", "group": "Large (Anlas)", "width": 1024, "height": 1536, "free": False},
    {"label": "Large Landscape", "group": "Large (Anlas)", "width": 1536, "height": 1024, "free": False},
    {"label": "Large Square", "group": "Large (Anlas)", "width": 1472, "height": 1472, "free": False},
]


def normalize_model(model: str) -> str:
    m = MODEL_ALIASES.get(model, model)
    return m if m in MODELS else "nai-diffusion-4-5-full"


def decode_base64_image(data: str, max_bytes: int = 12 * 1024 * 1024) -> Image.Image:
    raw_b64 = data.split(",", 1)[1] if "," in data else data
    try:
        raw = base64.b64decode(raw_b64, validate=False)
    except Exception as e:
        raise ValueError("Invalid base64 image data") from e
    if len(raw) > max_bytes:
        raise ValueError("Uploaded image exceeds 12MB limit")
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
        return img
    except Exception as e:
        raise ValueError("Unsupported or corrupted image") from e


def _parse_char_position(pos: Optional[str]) -> Optional[str | tuple[float, float]]:
    if not pos or pos.upper() == "AUTO":
        return None
    up = pos.strip().upper()
    if len(up) == 2 and up[0] in "ABCDE" and up[1] in "12345":
        return up
    if "," in pos:
        try:
            xs, ys = pos.split(",", 1)
            x = max(0.0, min(1.0, float(xs.strip())))
            y = max(0.0, min(1.0, float(ys.strip())))
            return (x, y)
        except ValueError:
            return None
    return None


def _pil_to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    pnginfo = PngInfo()
    for key, value in (img.info or {}).items():
        if isinstance(value, str):
            pnginfo.add_text(key, value)
    img.save(buf, format="PNG", pnginfo=pnginfo)
    return buf.getvalue()


def _normalize_uc_preset(model: str, uc_preset: str) -> str:
    if model == V5_FULL_MEDIUM:
        return "strong"
    allowed = UNDESIRED_CONTENT_PRESETS.get(model)
    if isinstance(allowed, dict):
        if uc_preset in allowed:
            return uc_preset
        return "light" if "light" in allowed else "strong"
    return uc_preset if uc_preset in ("strong", "light", "furry_focus", "human_focus", "none") else "light"


def build_sdk_params(params: dict[str, Any]) -> GenerateImageParams:
    model = normalize_model(params.get("model", "nai-diffusion-4-5-full"))
    model_meta = MODEL_MAP[model]
    is_medium = model == V5_FULL_MEDIUM

    seed = params.get("seed")
    if seed is None:
        seed = random.randint(0, 4294967295)

    sampler = "k_euler_ancestral" if is_medium else params.get("sampler", "k_euler_ancestral")
    if sampler not in SAMPLERS:
        sampler = "k_euler_ancestral"

    noise_schedule = params.get("noise_schedule", "karras")
    if noise_schedule not in NOISE_SCHEDULES:
        noise_schedule = "karras"

    uc_preset = _normalize_uc_preset(model, params.get("uc_preset", "light"))
    effective_steps = int(model_meta["fixed_steps"]) if model_meta.get("fixed_steps") else int(params.get("steps", 28))

    kwargs: dict[str, Any] = {
        "prompt": params["prompt"],
        "negative_prompt": None if is_medium else (params.get("negative_prompt") or None),
        "model": model,
        "size": (int(params.get("width", 832)), int(params.get("height", 1216))),
        "steps": effective_steps,
        "scale": float(params.get("scale", model_meta["default_scale"])),
        "cfg_rescale": 0.0 if is_medium else float(params.get("cfg_rescale", 0.0)),
        "variety_boost": bool(params.get("variety_boost", False)),
        "sampler": sampler,
        "noise_schedule": noise_schedule,
        "seed": int(seed),
        "n_samples": int(params.get("n_samples", 1)),
        "quality": bool(params.get("quality_toggle", True)),
        "uc_preset": uc_preset,
    }

    if model_meta["supports_straight_alpha"]:
        kwargs["straight_alpha"] = bool(params.get("straight_alpha", False))

    char_list = params.get("character_prompts") or []
    if char_list and model_meta["supports_characters"]:
        sdk_chars: list[Character] = []
        for cp in char_list[:6]:
            if isinstance(cp, dict):
                cp_prompt = (cp.get("prompt") or "").strip()
                cp_uc = "" if is_medium else (cp.get("uc") or "")
                cp_pos = cp.get("position")
                cp_enabled = cp.get("enabled", True)
            else:
                cp_prompt = (cp.prompt or "").strip()
                cp_uc = "" if is_medium else (cp.uc or "")
                cp_pos = cp.position
                cp_enabled = getattr(cp, "enabled", True)
            if not cp_prompt:
                continue
            sdk_chars.append(
                Character(
                    prompt=cp_prompt,
                    negative_prompt=cp_uc,
                    position=_parse_char_position(cp_pos),
                    enabled=bool(cp_enabled),
                )
            )
        if sdk_chars:
            kwargs["characters"] = sdk_chars

    i2i_raw = params.get("i2i")
    if i2i_raw:
        img_b64 = i2i_raw["image_base64"] if isinstance(i2i_raw, dict) else i2i_raw.image_base64
        strength = i2i_raw.get("strength", 0.7) if isinstance(i2i_raw, dict) else i2i_raw.strength
        noise = i2i_raw.get("noise", 0.0) if isinstance(i2i_raw, dict) else i2i_raw.noise
        kwargs["i2i"] = I2iParams(
            image=decode_base64_image(img_b64),
            strength=float(strength),
            noise=float(noise),
            seed=int(seed),
        )

    vibes_raw = params.get("vibe_transfers") or []
    if vibes_raw and model_meta["supports_vibe"]:
        cn_images = []
        for vb in vibes_raw[:4]:
            img_b64 = vb["image_base64"] if isinstance(vb, dict) else vb.image_base64
            strength = vb.get("strength", 0.6) if isinstance(vb, dict) else vb.strength
            info_ext = vb.get("info_extracted", 0.7) if isinstance(vb, dict) else vb.info_extracted
            cn_images.append(
                ControlNetImage(
                    image=decode_base64_image(img_b64),
                    strength=float(strength),
                    info_extracted=float(info_ext),
                    controlnet_model=model,
                )
            )
        if cn_images:
            kwargs["controlnet"] = ControlNet(images=cn_images)

    char_refs_raw = params.get("character_references") or []
    if char_refs_raw and model_meta["supports_char_ref"]:
        sdk_refs = []
        for cr in char_refs_raw[:4]:
            img_b64 = cr["image_base64"] if isinstance(cr, dict) else cr.image_base64
            ref_type = cr.get("type", "character&style") if isinstance(cr, dict) else cr.type
            strength = cr.get("strength", 1.0) if isinstance(cr, dict) else cr.strength
            fidelity = cr.get("fidelity", 1.0) if isinstance(cr, dict) else cr.fidelity
            sdk_refs.append(
                CharacterReference(
                    image=decode_base64_image(img_b64),
                    type=ref_type,
                    strength=float(strength),
                    fidelity=float(fidelity),
                )
            )
        if sdk_refs:
            kwargs["character_references"] = sdk_refs

    return GenerateImageParams(**kwargs)


def estimate_web_cost(params: dict[str, Any]) -> int:
    """Estimate Anlas cost for a Web UI request without decoding uploaded images."""
    model = normalize_model(params.get("model", "nai-diffusion-4-5-full"))
    i2i_raw = params.get("i2i")
    has_i2i = bool(i2i_raw)
    i2i_strength = 0.7
    if i2i_raw:
        i2i_strength = float(i2i_raw.get("strength", 0.7) if isinstance(i2i_raw, dict) else i2i_raw.strength)
    return estimate_lightweight_cost(
        model=model,
        width=int(params.get("width", 832)),
        height=int(params.get("height", 1216)),
        steps=int(params.get("steps", 28)),
        n_samples=int(params.get("n_samples", 1)),
        has_i2i=has_i2i,
        i2i_strength=i2i_strength,
        vibe_count=len(params.get("vibe_transfers") or []),
        char_ref_count=len(params.get("character_references") or []),
    )


def estimate_lightweight_cost(
    *,
    model: str,
    width: int,
    height: int,
    steps: int,
    n_samples: int = 1,
    has_i2i: bool = False,
    i2i_strength: float = 0.7,
    vibe_count: int = 0,
    char_ref_count: int = 0,
) -> int:
    """Fast Anlas estimate from scalar parameters only."""
    norm_model = normalize_model(model)
    model_meta = MODEL_MAP[norm_model]
    dummy_img = Image.new("RGB", (64, 64))

    effective_steps = int(model_meta["fixed_steps"]) if model_meta.get("fixed_steps") else steps
    sdk_p = GenerateImageParams(
        prompt="estimate",
        model=norm_model,
        size=(width, height),
        steps=effective_steps,
        n_samples=n_samples,
        uc_preset=_normalize_uc_preset(norm_model, "light"),
    )
    if has_i2i:
        sdk_p.i2i = I2iParams(image=dummy_img, strength=float(i2i_strength), noise=0.0)
    if vibe_count > 0 and model_meta["supports_vibe"]:
        sdk_p.controlnet = ControlNet(
            images=[ControlNetImage(image=dummy_img, controlnet_model=norm_model) for _ in range(min(4, vibe_count))]
        )
    if char_ref_count > 0 and model_meta["supports_char_ref"]:
        sdk_p.character_references = [
            CharacterReference(image=dummy_img) for _ in range(min(4, char_ref_count))
        ]

    est = calculate_anlas_from_params(sdk_p, is_opus=True)
    return int(est.total_anlas)


def estimate_proxy_generation_cost(req_data: dict[str, Any]) -> int:
    """Estimate Anlas cost for a raw /ai/generate-image(-stream) proxy payload."""
    model = req_data.get("model", "nai-diffusion-4-5-full")
    raw_params = req_data.get("parameters") or {}
    action = req_data.get("action", "generate")
    try:
        api_params = ImageParameters(
            width=int(raw_params.get("width", 832)),
            height=int(raw_params.get("height", 1216)),
            steps=int(raw_params.get("steps", 28)),
            n_samples=int(raw_params.get("n_samples", 1)),
            strength=raw_params.get("strength"),
            image=raw_params.get("image") if action in ("img2img", "infill") else None,
            mask=raw_params.get("mask") if action == "infill" else None,
            sm=bool(raw_params.get("sm", False)),
            sm_dyn=bool(raw_params.get("sm_dyn", False)),
            director_reference_images=raw_params.get("director_reference_images"),
            reference_image_multiple=raw_params.get("reference_image_multiple"),
        )
        est = calculate_anlas(model, api_params, is_opus=True)
        return int(est.total_anlas)
    except Exception as e:
        logger.debug("Falling back to heuristic proxy Anlas calculation: %s", e)
        w = int(raw_params.get("width", 832))
        h = int(raw_params.get("height", 1216))
        steps = int(raw_params.get("steps", 28))
        n = int(raw_params.get("n_samples", 1))
        if steps <= 28 and n <= 1 and w * h <= 1024 * 1024 and action == "generate":
            return 0
        return max(2, math.ceil((w * h * steps * n) / (1024 * 1024) * 0.6))


def estimate_proxy_augment_cost(req_data: dict[str, Any]) -> int:
    req_type = req_data.get("req_type", "colorize")
    width = int(req_data.get("width", 1024))
    height = int(req_data.get("height", 1024))
    try:
        est = calculate_augment_anlas(req_type, width, height, is_opus=True)
        return int(est.total_anlas)
    except Exception:
        return 5


def estimate_proxy_upscale_cost(req_data: dict[str, Any]) -> int:
    width = int(req_data.get("width", 1024))
    height = int(req_data.get("height", 1024))
    scale = int(req_data.get("scale", 4))
    pixels = max(1, width * height)
    # Conservative Opus upscale pricing (7 Anlas at ~1MP 4x, scaling with area)
    base = max(4, math.ceil((pixels / (1024 * 1024)) * (7 if scale >= 4 else 5)))
    return base


@dataclass
class GenerationResult:
    image_bytes: bytes
    images: list[bytes]
    cost_anlas: int
    seed: int


class NAIClient:
    def __init__(self, api_token: str):
        self.api_token = api_token
        self._client = AsyncNovelAI(api_key=api_token, timeout=120.0)
        self._tag_cache: dict[tuple[str, str, str], tuple[float, list[dict[str, Any]]]] = {}
        self._sub_cache: Optional[tuple[float, dict[str, Any]]] = None

    async def close(self) -> None:
        await self._client.close()

    async def generate(self, **params: Any) -> GenerationResult:
        sdk_params = build_sdk_params(params)
        est = calculate_anlas_from_params(sdk_params, is_opus=True)
        cost = int(est.total_anlas)
        seed = int(sdk_params.seed)

        logger.info(
            "Generating image: model=%s, size=%s, steps=%d, n=%d, seed=%d, est_anlas=%d",
            sdk_params.model,
            sdk_params.size,
            sdk_params.steps,
            sdk_params.n_samples,
            seed,
            cost,
        )

        pil_images = await self._client.image.generate(sdk_params)
        png_list = [_pil_to_png_bytes(img) for img in pil_images]

        return GenerationResult(
            image_bytes=png_list[0],
            images=png_list,
            cost_anlas=cost,
            seed=seed,
        )

    async def suggest_tags(
        self, query: str, model: str = "nai-diffusion-4-5-full", lang: str = "en"
    ) -> list[dict[str, Any]]:
        norm_model = normalize_model(model)
        key = (norm_model, lang, query.strip().lower())
        now = time.monotonic()

        cached = self._tag_cache.get(key)
        if cached and now - cached[0] < 300:
            return cached[1]

        req = SuggestTagsParams(prompt=query, model=norm_model)
        if lang == "jp":
            raw = await self._client.image.suggest_tags_jp(req)
            items = [
                {"tag": item.en_tag, "display": f"{item.jp_tag} → {item.en_tag}", "count": item.power}
                for item in raw
            ]
        else:
            raw = await self._client.image.suggest_tags(req)
            items = [
                {"tag": item.tag, "display": item.tag, "count": item.count, "confidence": item.confidence}
                for item in raw
            ]

        if len(self._tag_cache) > 500:
            # Prune oldest half
            for k in list(self._tag_cache.keys())[:250]:
                self._tag_cache.pop(k, None)
        self._tag_cache[key] = (now, items)
        return items

    async def get_upstream_subscription(self, force_refresh: bool = False) -> dict[str, Any]:
        now = time.monotonic()
        if not force_refresh and self._sub_cache and now - self._sub_cache[0] < 60:
            return self._sub_cache[1]
        sub = await self._client.user.get_subscription()
        data = {
            "available": True,
            "tier": sub.tier_name,
            "active": sub.active,
            "fixed_anlas": sub.training_steps_left.fixed_training_steps_left,
            "purchased_anlas": sub.training_steps_left.purchased_training_steps,
            "total_anlas": sub.anlas,
        }
        self._sub_cache = (now, data)
        return data
