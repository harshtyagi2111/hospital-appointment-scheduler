from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy import create_engine, String, Integer, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")

class Base(DeclarativeBase):
    pass

class Branch(Base):
    __tablename__ = "branches"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    address: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    providers: Mapped[list["Provider"]] = relationship(back_populates="branch")

class Provider(Base):
    __tablename__ = "providers"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    specialty: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    branch_id: Mapped[str] = mapped_column(ForeignKey("branches.id"))
    branch: Mapped["Branch"] = relationship(back_populates="providers")

class Appointment(Base):
    __tablename__ = "appointments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_name: Mapped[str] = mapped_column(String, nullable=False)
    phone: Mapped[str] = mapped_column(String, nullable=False)
    patient_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    modality: Mapped[str] = mapped_column(String, default="in_person")
    specialty: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    provider_id: Mapped[str] = mapped_column(ForeignKey("providers.id"))
    branch_id: Mapped[str] = mapped_column(ForeignKey("branches.id"))
    start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    duration_min: Mapped[int] = mapped_column(Integer, default=20)
    notes: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    canceled: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

def init_db():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        # Seed one branch and two providers if empty
        if db.query(Branch).count() == 0:
            b = Branch(id=os.getenv("DEFAULT_BRANCH_ID","BLR-KOR"), name="Koramangala Clinic", address="Koramangala, Bengaluru")
            db.add(b)
            db.flush()
            p1 = Provider(id="DR123", name="Dr. A. Rao", specialty="Orthopedics", branch=b)
            p2 = Provider(id="DR456", name="Dr. N. Iyer", specialty="Dermatology", branch=b)
            db.add_all([p1, p2])
            db.commit()
