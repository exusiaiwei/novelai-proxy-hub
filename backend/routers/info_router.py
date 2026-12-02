import io
import json
import logging
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from PIL import Image

from auth import can_use_v5, get_current_user
from limiter import limiter
from models import User
from nai_client import MODEL_CATALOG, NOISE_SCHEDULES, RESOLUTIONS, SAMPLERS, UC_PRESETS
from routers.generate_router import generation_queue

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/info", tags=["info"])

nai_client = None


def set_nai_client(client):
    global nai_client
    nai_client = client


@router.get("/models")
async def list_models(user: User = Depends(get_current_user)):
    vip = can_use_v5(user)
    return [
        {
            **m,
            "locked": bool(m["vip_only"] and not vip),
        }
        for m in MODEL_CATALOG
    ]


@router.get("/samplers")
async def list_samplers(_: User = Depends(get_current_user)):
    return SAMPLERS


@router.get("/noise-schedules")
async def list_noise_schedules(_: User = Depends(get_current_user)):
    return NOISE_SCHEDULES


@router.get("/uc-presets")
async def list_uc_presets(_: User = Depends(get_current_user)):
    return UC_PRESETS


@router.get("/resolutions")
async def list_resolutions(_: User = Depends(get_current_user)):
    return RESOLUTIONS


@router.get("/queue")
async def queue_info(_: User = Depends(get_current_user)):
    return {"queue_length": generation_queue.queue_length if generation_queue else 0}


@router.get("/suggest-tags")
@limiter.limit("60/minute")
async def suggest_tags(
    request: Request,
    q: str = Query(..., min_length=1, max_length=120),
    model: str = Query("nai-diffusion-4-5-full"),
    lang: Literal["en", "jp"] = Query("en"),
    _: User = Depends(get_current_user),
):
    if not nai_client:
        return []
    try:
        return await nai_client.suggest_tags(q, model=model, lang=lang)
    except Exception as e:
        logger.debug("Tag suggestion failed for %r: %s", q, e)
        return []


def _infer_model_from_source(source: str | None) -> str | None:
    if not source:
        return None
    exact = {
        "NovelAI Diffusion V4.5 4BDE2A90": "nai-diffusion-4-5-full",
        "NovelAI Diffusion V4.5 1229B44F": "nai-diffusion-4-5-full",
        "NovelAI Diffusion V4.5 C02D4F98": "nai-diffusion-4-5-curated",
        "NovelAI Diffusion V4.5 5AB8117C": "nai-diffusion-4-5-curated",
        "NovelAI Diffusion V4 37442FCA": "nai-diffusion-4-full",
        "NovelAI Diffusion V4 7ABFFA2A": "nai-diffusion-4-curated-preview",
        "NovelAI Diffusion V4 F6302A9D": "nai-diffusion-4-full",
    }
    if source in exact:
        return exact[source]
    s = source.lower()
    if "v5" in s:
        if "curated" in s:
            return "nai-diffusion-5-curated"
        if "medium" in s:
            return "nai-diffusion-5-full-medium"
        return "nai-diffusion-5-full"
    if "v4.5" in s:
        return "nai-diffusion-4-5-curated" if "curated" in s else "nai-diffusion-4-5-full"
    if "v4" in s:
        return "nai-diffusion-4-curated-preview" if "curated" in s else "nai-diffusion-4-full"
    if "furry" in s:
        return "nai-diffusion-furry-3"
    if "stable diffusion" in s or "v3" in s:
        return "nai-diffusion-3"
    return None


@router.post("/parse-image")
async def parse_image(
    file: UploadFile = File(...),
    _: User = Depends(get_current_user),
):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not an image file")

    data = await file.read()
    if len(data) > 12 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File too large (max 12MB)")

    try:
        from novelai.utils.metadata import extract_metadata

        image = Image.open(io.BytesIO(data))
        meta = extract_metadata(image)

        raw_info = None
        if meta.png_info and meta.png_info.get("Comment"):
            raw_info = meta.png_info
        elif meta.alpha_info and meta.alpha_info.get("Comment"):
            raw_info = meta.alpha_info

        if not raw_info:
            raise ValueError("No NAI metadata found")

        comment_raw = raw_info.get("Comment")
        if isinstance(comment_raw, str):
            comment = json.loads(comment_raw)
        elif isinstance(comment_raw, dict):
            comment = comment_raw
        else:
            raise ValueError("Invalid NAI Comment metadata")

        characters = []
        v4p = comment.get("v4_prompt")
        v4n = comment.get("v4_negative_prompt")
        use_coords = bool(v4p.get("use_coords", False)) if isinstance(v4p, dict) else False
        if isinstance(v4p, dict):
            char_captions = v4p.get("caption", {}).get("char_captions", []) or []
            neg_char_captions = (
                v4n.get("caption", {}).get("char_captions", []) or []
                if isinstance(v4n, dict)
                else []
            )
            for i, cc in enumerate(char_captions):
                char_prompt = cc.get("char_caption", "")
                char_uc = neg_char_captions[i].get("char_caption", "") if i < len(neg_char_captions) else ""
                centers = cc.get("centers", [])
                position = "AUTO"
                if use_coords and centers:
                    c = centers[0]
                    if isinstance(c, str):
                        position = c
                    elif isinstance(c, dict) and "x" in c and "y" in c:
                        position = f"{float(c['x']):.2f},{float(c['y']):.2f}"
                characters.append(
                    {
                        "prompt": char_prompt,
                        "uc": char_uc,
                        "position": position,
                        "enabled": True,
                    }
                )

        source = raw_info.get("Source")
        software = raw_info.get("Software")
        model_id = _infer_model_from_source(source)

        uc_map = {0: "strong", 1: "light", 2: "furry_focus", 3: "none"}
        uc_preset = uc_map.get(comment.get("ucPreset"), "light")

        return {
            "prompt": comment.get("prompt") or raw_info.get("Description") or "",
            "negative_prompt": comment.get("uc") or "",
            "steps": comment.get("steps"),
            "scale": comment.get("scale"),
            "cfg_rescale": comment.get("cfg_rescale", 0.0),
            "noise_schedule": comment.get("noise_schedule"),
            "variety_boost": bool(comment.get("skip_cfg_above_sigma")),
            "quality_toggle": comment.get("qualityToggle", True),
            "uc_preset": uc_preset,
            "width": comment.get("width") or image.width,
            "height": comment.get("height") or image.height,
            "seed": comment.get("seed"),
            "sampler": comment.get("sampler"),
            "model": model_id,
            "software": software,
            "source": source,
            "characters": characters,
        }

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No NAI metadata found in this image",
        )
    except Exception as e:
        logger.warning("Failed to parse image metadata: %s", e)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to parse image metadata",
        )
