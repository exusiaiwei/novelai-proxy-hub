from datetime import datetime, date
from typing import Optional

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
    quota_daily: int
    quota_used_today: int
    quota_reset_date: date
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
    recent_logs: list["GenerationLogResponse"]


class CharacterPromptParam(BaseModel):
    prompt: str = Field(..., max_length=500)
    uc: Optional[str] = Field(None, max_length=500)
    position: Optional[str] = "AUTO"


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)
    negative_prompt: Optional[str] = Field(None, max_length=1000)
    model: str = "nai-diffusion-4-5-full"
    sampler: str = "k_euler_ancestral"
    steps: int = Field(28, ge=1, le=28)
    scale: float = Field(6.0, ge=0, le=10)
    width: int = Field(832, ge=512, le=1536)
    height: int = Field(1216, ge=512, le=1536)
    seed: Optional[int] = Field(None, ge=0, le=4294967295)
    quality_toggle: bool = True
    character_prompts: Optional[list[CharacterPromptParam]] = Field(None, max_length=6)


class GenerateResponse(BaseModel):
    task_id: str
    position: int
    estimated_wait: float


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    position: int
    estimated_wait: float
    error: Optional[str] = None


class AdminUserUpdate(BaseModel):
    quota_daily: Optional[int] = Field(None, ge=0)
    anlas_monthly: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None
    role: Optional[str] = None


class InviteCodeCreate(BaseModel):
    count: int = Field(1, ge=1, le=50)


class InviteCodeResponse(BaseModel):
    id: int
    code: str
    created_by_username: str
    used_by_username: Optional[str] = None
    used_at: Optional[datetime] = None
    created_at: datetime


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
    created_at: datetime
    completed_at: Optional[datetime]


class StatsResponse(BaseModel):
    total_users: int
    active_users: int
    generations_today: int
    queue_length: int
