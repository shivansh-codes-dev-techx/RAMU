from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String, Float
from sqlalchemy.orm import relationship
from app.database.session import Base

class FarmerAccount(Base):
    __tablename__ = "farmer_accounts"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    # The unique constraint supplies the required lookup index; do not add a
    # second non-unique index for the same column.
    mobile_number_normalized = Column(String(20), unique=True, nullable=False)
    pin_hash = Column(String(255), nullable=False)
    recovery_code_hash = Column(String(255), nullable=False)
    state = Column(String(80), nullable=True, default="उत्तर प्रदेश")
    district = Column(String(80), nullable=True)
    block_tehsil = Column(String(120), nullable=True)
    village = Column(String(120), nullable=True)
    preferred_language = Column(String(20), nullable=False, default="hi")
    onboarding_status = Column(String(30), nullable=False, default="account_created")
    is_active = Column(Boolean, nullable=False, default=True)
    failed_login_count = Column(Integer, nullable=False, default=0)
    locked_until = Column(DateTime, nullable=True)
    last_login_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    farms = relationship("FarmPlot", back_populates="account", cascade="all, delete-orphan")

class FarmPlot(Base):
    __tablename__ = "farm_plots"
    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey("farmer_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_name = Column(String(120), nullable=True)
    area = Column(Float, nullable=False)
    area_unit = Column(String(20), nullable=False)
    soil_type = Column(String(80), nullable=True)
    irrigation_type = Column(String(80), nullable=True)
    water_source = Column(String(120), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    account = relationship("FarmerAccount", back_populates="farms")
    crops = relationship("FarmCrop", back_populates="plot", cascade="all, delete-orphan")

class FarmCrop(Base):
    __tablename__ = "farm_crops"
    id = Column(Integer, primary_key=True)
    plot_id = Column(Integer, ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = Column(String(120), nullable=False)
    cultivated_area = Column(Float, nullable=True)
    area_unit = Column(String(20), nullable=True)
    sowing_date = Column(String(20), nullable=True)
    current_stage = Column(String(120), nullable=True)
    season = Column(String(80), nullable=True)
    next_crop_plan = Column(String(120), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    plot = relationship("FarmPlot", back_populates="crops")

class AuthSession(Base):
    __tablename__ = "auth_sessions"
    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey("farmer_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    # Uniqueness supplies the required lookup index; a second non-unique index
    # would be redundant.
    token_hash = Column(String(64), unique=True, nullable=False)
    csrf_token_hash = Column(String(64), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    last_used_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    revoked_at = Column(DateTime, nullable=True)

Index("ix_auth_sessions_active", AuthSession.account_id, AuthSession.revoked_at)
