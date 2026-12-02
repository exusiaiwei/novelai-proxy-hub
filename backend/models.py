import secrets
from datetime import date, datetime

from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from database import Base


def generate_api_token() -> str:
    return f"nsk-{secrets.token_hex(24)}"


def current_iso_week(d: date | None = None) -> str:
    target = d or date.today()
    iso_year, iso_week, _ = target.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    role = Column(String(10), nullable=False, default="user")
    is_vip = Column(Boolean, nullable=False, default=False)

    quota_daily = Column(Integer, nullable=False, default=30)
    quota_used_today = Column(Integer, nullable=False, default=0)
    quota_reset_date = Column(Date, nullable=False, default=date.today)

    v5_quota_daily = Column(Integer, nullable=False, default=0)
    v5_used_today = Column(Integer, nullable=False, default=0)
    v5_quota_weekly = Column(Integer, nullable=False, default=0)
    v5_used_week = Column(Integer, nullable=False, default=0)
    v5_reset_week = Column(String(10), nullable=False, default=current_iso_week)

    anlas_monthly = Column(Integer, nullable=False, default=0)
    anlas_used_month = Column(Integer, nullable=False, default=0)
    anlas_reset_month = Column(String(7), nullable=False, default=lambda: date.today().strftime("%Y-%m"))

    invited_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    invite_code_used = Column(String(20), nullable=True)
    api_token = Column(String(60), unique=True, nullable=False, default=generate_api_token, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    is_active = Column(Boolean, nullable=False, default=True)
    agreed_tos = Column(Boolean, nullable=False, default=False)
    agreed_at = Column(DateTime, nullable=True)

    inviter = relationship("User", remote_side="User.id", lazy="selectin")
    generation_logs = relationship("GenerationLog", back_populates="user")


class InviteCode(Base):
    __tablename__ = "invite_codes"

    id = Column(Integer, primary_key=True)
    code = Column(String(20), unique=True, nullable=False, index=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    used_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    grants_vip = Column(Boolean, nullable=False, default=False)
    vip_v5_daily = Column(Integer, nullable=True)
    vip_v5_weekly = Column(Integer, nullable=True)
    note = Column(String(100), nullable=True)

    creator = relationship("User", foreign_keys=[created_by], lazy="selectin")
    consumer = relationship("User", foreign_keys=[used_by], lazy="selectin")


class GenerationLog(Base):
    __tablename__ = "generation_logs"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    prompt = Column(Text, nullable=False)
    negative_prompt = Column(Text, nullable=True)
    model = Column(String(64), nullable=False)
    sampler = Column(String(30), nullable=False)
    steps = Column(Integer, nullable=False)
    scale = Column(Float, nullable=False)
    width = Column(Integer, nullable=False)
    height = Column(Integer, nullable=False)
    seed = Column(Integer, nullable=True)
    status = Column(String(20), nullable=False, default="queued")
    error_message = Column(Text, nullable=True)
    cost_anlas = Column(Integer, nullable=False, default=0)
    source = Column(String(16), nullable=False, default="web")
    endpoint = Column(String(64), nullable=False, default="/api/generate")
    is_v5 = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="generation_logs", lazy="selectin")
