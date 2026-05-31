import logging
import random
from dataclasses import dataclass
from typing import Optional

from pydantic import SecretStr

from schemas import CharacterPromptParam

logger = logging.getLogger(__name__)

MODELS = {
    "nai-diffusion-4-5-full": "NAI Diffusion V4.5 Full",
    "nai-diffusion-4-5-curated": "NAI Diffusion V4.5 Curated",
    "nai-diffusion-4-full": "NAI Diffusion V4 Full",
    "nai-diffusion-4-curated-preview": "NAI Diffusion V4 Curated",
    "nai-diffusion-3": "NAI Diffusion V3",
    "nai-diffusion-furry-3": "NAI Diffusion Furry V3",
}

SAMPLERS = [
    "k_euler_ancestral",
    "k_euler",
    "k_dpmpp_2m",
    "k_dpmpp_sde",
    "k_dpm_2",
    "ddim",
]

RESOLUTIONS = [
    {"label": "Portrait (832x1216)", "width": 832, "height": 1216},
    {"label": "Portrait (768x1344)", "width": 768, "height": 1344},
    {"label": "Portrait (896x1152)", "width": 896, "height": 1152},
    {"label": "Landscape (1216x832)", "width": 1216, "height": 832},
    {"label": "Landscape (1344x768)", "width": 1344, "height": 768},
    {"label": "Landscape (1152x896)", "width": 1152, "height": 896},
    {"label": "Square (1024x1024)", "width": 1024, "height": 1024},
]


@dataclass
class GenerationResult:
    image_bytes: bytes
    cost_anlas: int
    seed: int


class NAIClient:
    def __init__(self, api_token: str):
        from novelai_python import ApiCredential

        self.credential = ApiCredential(api_token=SecretStr(api_token))

    async def generate(
        self,
        prompt: str,
        negative_prompt: Optional[str] = None,
        model: str = "nai-diffusion-4-5-full",
        sampler: str = "k_euler_ancestral",
        steps: int = 23,
        scale: float = 6.0,
        width: int = 832,
        height: int = 1216,
        seed: Optional[int] = None,
        quality_toggle: bool = True,
        character_prompts: Optional[list[CharacterPromptParam]] = None,
    ) -> GenerationResult:
        from novelai_python import GenerateImageInfer
        from novelai_python.sdk.ai.generate_image import Model, Sampler, UCPreset

        if seed is None:
            seed = random.randint(0, 4294967295)

        steps = min(steps, 28)

        if model not in MODELS:
            model = "nai-diffusion-4-5-full"

        build_kwargs = dict(
            prompt=prompt,
            model=Model(model),
            sampler=Sampler(sampler),
            steps=steps,
            width=width,
            height=height,
            seed=seed,
            ucPreset=UCPreset.TYPE0,
            qualityToggle=quality_toggle,
        )

        if negative_prompt:
            build_kwargs["negative_prompt"] = negative_prompt

        if character_prompts and model in (
            "nai-diffusion-4-5-full",
            "nai-diffusion-4-5-curated",
            "nai-diffusion-4-full",
            "nai-diffusion-4-curated-preview",
        ):
            from novelai_python.sdk.ai.generate_image import Character
            from novelai_python.sdk.ai.generate_image.schema import PositionMap

            chars = []
            for cp in character_prompts[:6]:
                pos = PositionMap.AUTO
                if cp.position and cp.position != "AUTO":
                    try:
                        pos = PositionMap[cp.position]
                    except KeyError:
                        pos = PositionMap.AUTO
                chars.append(Character(prompt=cp.prompt, uc=cp.uc or "", center=pos))
            build_kwargs["character_prompts"] = chars

        gen = GenerateImageInfer.build_generate(**build_kwargs)
        gen.parameters.scale = scale
        cost = gen.calculate_cost(is_opus=True)

        logger.info("Generating image: model=%s, size=%dx%d, steps=%d, seed=%d", model, width, height, steps, seed)

        result = await gen.request(session=self.credential)
        png_bytes = result.files[0][1]

        return GenerationResult(image_bytes=png_bytes, cost_anlas=cost, seed=seed)
