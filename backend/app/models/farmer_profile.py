from sqlalchemy import Column, Float, Integer, JSON, String, Text, ForeignKey
from app.database.session import Base


class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), unique=True, index=True, nullable=False)
    account_id = Column(Integer, ForeignKey("farmer_accounts.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(120), nullable=True)
    state = Column(String(80), nullable=True)
    district = Column(String(80), nullable=True)
    village = Column(String(120), nullable=True)
    land_area = Column(Float, nullable=True)
    land_unit = Column(String(20), nullable=True)
    soil_type = Column(String(80), nullable=True)
    irrigation_available = Column(String(20), nullable=True)
    water_source = Column(String(120), nullable=True)
    primary_crops = Column(JSON, nullable=True)
    current_season = Column(String(80), nullable=True)
    current_crops = Column(JSON, nullable=True)
    previous_cropping_history = Column(JSON, nullable=True)
    preferred_language = Column(String(20), nullable=True)
    preferences = Column(JSON, nullable=True)
    notes = Column(Text, nullable=True)
