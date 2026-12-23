from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.database import Base


class Ball(Base):
    __tablename__ = "balls"

    id = Column(Integer, primary_key=True, index=True)

    match_id = Column(
        String(50),
        ForeignKey("matches.id"),
        nullable=False,
        index=True
    )

    seq = Column(Integer, nullable=False)
    innings = Column(Integer, nullable=False)
    batting_team = Column(String(100), nullable=False)

    runs = Column(Integer, default=0, nullable=False)
    extras = Column(Integer, default=0, nullable=False)
    extra_type = Column(String(20), nullable=True)
    wicket = Column(Boolean, default=False, nullable=False)
    is_legal = Column(Boolean, default=True, nullable=False)

    description = Column(String(255), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
