import io
import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from PIL import Image

from auth import get_current_user
from models import User
from nai_client import MODELS, RESOLUTIONS, SAMPLERS
from routers.generate_router import generation_queue

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/info", tags=["info"])


@router.get("/models")
async def list_models(_: User = Depends(get_current_user)):
    return [{"id": k, "name": v} for k, v in MODELS.items()]


@router.get("/samplers")
async def list_samplers(_: User = Depends(get_current_user)):
    return SAMPLERS


@router.get("/resolutions")
async def list_resolutions(_: User = Depends(get_current_user)):
    return RESOLUTIONS


@router.get("/queue")
async def queue_info(_: User = Depends(get_current_user)):
    return {"queue_length": generation_queue.queue_length if generation_queue else 0}


@router.post("/parse-image")
async def parse_image(
    file: UploadFile = File(...),
    _: User = Depends(get_current_user),
):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not an image file")

    data = await file.read()
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File too large (max 10MB)")

    SOURCE_TO_MODEL = {
        "NovelAI Diffusion V4.5 4BDE2A90": "nai-diffusion-4-5-full",
        "NovelAI Diffusion V4.5 C02D4F98": "nai-diffusion-4-5-curated",
        "NovelAI Diffusion V4 37442FCA": "nai-diffusion-4-full",
        "NovelAI Diffusion V4 7ABFFA2A": "nai-diffusion-4-curated-preview",
    }

    try:
        from novelai_python.tool.image_metadata import ImageMetadata

        image = Image.open(io.BytesIO(data))
        meta = ImageMetadata.load_image(image)

        if not meta or not meta.Comment:
            raise ValueError("No NAI metadata found")

        comment = meta.Comment

        characters = []
        v4p = comment.v4_prompt
        v4n = comment.v4_negative_prompt
        if v4p and isinstance(v4p, dict):
            char_captions = v4p.get("caption", {}).get("char_captions", [])
            neg_char_captions = []
            if v4n and isinstance(v4n, dict):
                neg_char_captions = v4n.get("caption", {}).get("char_captions", [])

            for i, cc in enumerate(char_captions):
                char_prompt = cc.get("char_caption", "")
                char_uc = ""
                if i < len(neg_char_captions):
                    char_uc = neg_char_captions[i].get("char_caption", "")

                centers = cc.get("centers", [])
                position = "AUTO"
                if centers:
                    c = centers[0]
                    if isinstance(c, str):
                        position = c
                    elif isinstance(c, dict) and "x" in c and "y" in c:
                        position = f"{c['x']},{c['y']}"

                characters.append({
                    "prompt": char_prompt,
                    "uc": char_uc,
                    "position": position,
                })

        model_id = None
        if meta.Source:
            model_id = SOURCE_TO_MODEL.get(meta.Source)
            logger.info("Image parse: Source=%r, model_id=%r", meta.Source, model_id)

        result = {
            "prompt": comment.prompt or "",
            "negative_prompt": comment.uc or "",
            "steps": comment.steps,
            "scale": comment.scale,
            "width": comment.width,
            "height": comment.height,
            "seed": comment.seed,
            "sampler": comment.sampler,
            "model": model_id,
            "software": meta.Software,
            "source": meta.Source,
            "characters": characters,
        }
        return result

    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No NAI metadata found in this image")
    except Exception as e:
        logger.warning("Failed to parse image metadata: %s", e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Failed to parse image metadata")
