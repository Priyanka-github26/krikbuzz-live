from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from app.database import Base


class Match(Base):
    __tablename__ = "matches"

    id = Column(String(50), primary_key=True)
    team1 = Column(String(100), nullable=False)
    team2 = Column(String(100), nullable=False)
    batting_team = Column(String(100), nullable=False)

    runs = Column(Integer, default=0, nullable=False)
    wickets = Column(Integer, default=0, nullable=False)
    legal_balls = Column(Integer, default=0, nullable=False)
    innings = Column(Integer, default=1, nullable=False)
    run_rate = Column(Float, default=0.0, nullable=False)

    status = Column(String(20), default="live", nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )