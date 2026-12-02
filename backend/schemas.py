from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(..., min_length=6, max_length=100)
    invite_code: str = Field(..., min_length=1, max_length=20)
    agree_tos: bool = Field(default=False)


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    is_vip: bool
    quota_daily: int
    quota_used_today: int
    quota_reset_date: date
    v5_quota_daily: int
    v5_used_today: int
    v5_quota_weekly: int
    v5_used_week: int
    v5_reset_week: str
    anlas_monthly: int
    anlas_used_month: int
    anlas_reset_month: str
    is_active: bool
    created_at: datetime
    invited_by_username: Optional[str] = None
    api_token: Optional[str] = None

    model_config = {"from_attributes": True}


class UserDashboardResponse(BaseModel):
    user: UserResponse
    total_generations: int
    generations_today: int
    v5_generations_total: int
    recent_logs: list["GenerationLogResponse"]


class CharacterPromptParam(BaseModel):
    prompt: str = Field(..., max_length=1000)
    uc: Optional[str] = Field(None, max_length=1000)
    # Supports "AUTO", 5x5 grid presets like "C3", or "0.25,0.50" free coordinates
    position: Optional[str] = "AUTO"
    enabled: bool = True


class I2iInputParam(BaseModel):
    image_base64: str = Field(..., min_length=16)
    strength: float = Field(0.7, ge=0.01, le=0.99)
    noise: float = Field(0.0, ge=0.0, le=0.99)


class VibeTransferParam(BaseModel):
    image_base64: str = Field(..., min_length=16)
    strength: float = Field(0.6, ge=0.01, le=1.0)
    info_extracted: float = Field(0.7, ge=0.01, le=1.0)


class CharacterReferenceParam(BaseModel):
    image_base64: str = Field(..., min_length=16)
    type: Literal["character", "style", "character&style"] = "character&style"
    strength: float = Field(1.0, ge=0.0, le=1.0)
    fidelity: float = Field(1.0, ge=0.0, le=1.0)


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=4000)
    negative_prompt: Optional[str] = Field(None, max_length=2000)
    model: str = "nai-diffusion-4-5-full"
    sampler: str = "k_euler_ancestral"
    noise_schedule: Literal["karras", "exponential", "polyexponential"] = "karras"
    steps: int = Field(28, ge=1, le=50)
    scale: float = Field(5.5, ge=0.0, le=10.0)
    cfg_rescale: float = Field(0.0, ge=0.0, le=1.0)
    variety_boost: bool = False
    width: int = Field(832, ge=64, le=1600)
    height: int = Field(1216, ge=64, le=1600)
    seed: Optional[int] = Field(None, ge=0, le=4294967295)
    n_samples: int = Field(1, ge=1, le=4)
    quality_toggle: bool = True
    uc_preset: Literal["strong", "light", "furry_focus", "human_focus", "none"] = "light"
    straight_alpha: bool = False
    character_prompts: Optional[list[CharacterPromptParam]] = Field(None, max_length=6)
    i2i: Optional[I2iInputParam] = None
    vibe_transfers: Optional[list[VibeTransferParam]] = Field(None, max_length=4)
    character_references: Optional[list[CharacterReferenceParam]] = Field(None, max_length=4)


class EstimateRequest(BaseModel):
    model: str = "nai-diffusion-4-5-full"
    steps: int = Field(28, ge=1, le=50)
    width: int = Field(832, ge=64, le=1600)
    height: int = Field(1216, ge=64, le=1600)
    n_samples: int = Field(1, ge=1, le=4)
    has_i2i: bool = False
    i2i_strength: float = Field(0.7, ge=0.01, le=0.99)
    vibe_count: int = Field(0, ge=0, le=4)
    char_ref_count: int = Field(0, ge=0, le=4)


class CostEstimateResponse(BaseModel):
    cost_anlas: int
    is_v5: bool
    requires_vip: bool
    opus_free: bool
    can_afford: bool
    reason: Optional[str] = None


class GenerateResponse(BaseModel):
    task_id: str
    position: int
    estimated_wait: float
    cost_anlas: int = 0
    is_v5: bool = False


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    position: int
    estimated_wait: float
    error: Optional[str] = None


class AdminUserUpdate(BaseModel):
    quota_daily: Optional[int] = Field(None, ge=0)
    is_vip: Optional[bool] = None
    v5_quota_daily: Optional[int] = Field(None, ge=0)
    v5_quota_weekly: Optional[int] = Field(None, ge=0)
    anlas_monthly: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None
    role: Optional[Literal["user", "admin"]] = None


class InviteCodeCreate(BaseModel):
    count: int = Field(1, ge=1, le=50)
    grants_vip: bool = False
    vip_v5_daily: Optional[int] = Field(None, ge=0, le=500)
    vip_v5_weekly: Optional[int] = Field(None, ge=0, le=5000)
    note: Optional[str] = Field(None, max_length=100)


class InviteCodeResponse(BaseModel):
    id: int
    code: str
    created_by_username: str
    used_by_username: Optional[str] = None
    used_at: Optional[datetime] = None
    created_at: datetime
    grants_vip: bool = False
    vip_v5_daily: Optional[int] = None
    vip_v5_weekly: Optional[int] = None
    note: Optional[str] = None


class GenerationLogResponse(BaseModel):
    id: int
    username: str
    prompt: str
    negative_prompt: Optional[str]
    model: str
    sampler: str
    steps: int
    scale: float
    width: int
    height: int
    seed: Optional[int]
    status: str
    error_message: Optional[str]
    cost_anlas: int
    source: str = "web"
    endpoint: str = "/api/generate"
    is_v5: bool = False
    created_at: datetime
    completed_at: Optional[datetime]


class StatsResponse(BaseModel):
    total_users: int
    active_users: int
    vip_users: int
    generations_today: int
    v5_generations_today: int
    v5_generations_week: int
    queue_length: int


class UpstreamStatusResponse(BaseModel):
    available: bool
    tier: Optional[str] = None
    active: Optional[bool] = None
    fixed_anlas: Optional[int] = None
    purchased_anlas: Optional[int] = None
    total_anlas: Optional[int] = None
    error: Optional[str] = None
