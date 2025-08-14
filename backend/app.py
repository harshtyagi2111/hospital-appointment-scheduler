from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from datetime import datetime, timedelta, date, time
from typing import List, Optional, Literal, Dict, Any
import os

from models import init_db, SessionLocal, Branch, Provider, Appointment

BOOKING_BUFFER_MIN = int(os.getenv("BOOKING_BUFFER_MIN","10"))

app = FastAPI(title="AstraSchedule API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    init_db()

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/branches", response_model=List[Dict[str, str]])
def get_branches():
    with SessionLocal() as db:
        rows = db.query(Branch).all()
        return [{"id": b.id, "name": b.name, "address": b.address} for b in rows]

@app.get("/providers", response_model=List[Dict[str, str]])
def get_providers(branch_id: Optional[str] = None):
    with SessionLocal() as db:
        q = db.query(Provider)
        if branch_id:
            q = q.filter(Provider.branch_id == branch_id)
        rows = q.all()
        return [{"id": p.id, "name": p.name, "specialty": p.specialty, "branch_id": p.branch_id} for p in rows]

class AvailabilityRequest(BaseModel):
    provider_id: str
    date: date
    duration_min: int = 20
    start_hour: int = 9
    end_hour: int = 17

class Slot(BaseModel):
    start: datetime
    end: datetime

@app.post("/availability", response_model=List[Slot])
def availability(req: AvailabilityRequest):
    with SessionLocal() as db:
        # Working window
        slots = []
        start_dt = datetime.combine(req.date, time(req.start_hour, 0))
        end_dt = datetime.combine(req.date, time(req.end_hour, 0))
        step = timedelta(minutes=req.duration_min + BOOKING_BUFFER_MIN)

        # Fetch booked for provider
        booked = db.query(Appointment).filter(
            Appointment.provider_id == req.provider_id,
            Appointment.canceled == False,
            Appointment.start >= start_dt - timedelta(hours=1),
            Appointment.start < end_dt + timedelta(hours=1),
        ).all()

        cur = start_dt
        while cur + timedelta(minutes=req.duration_min) <= end_dt:
            slot_ok = True
            for ap in booked:
                ap_end = ap.start + timedelta(minutes=ap.duration_min + BOOKING_BUFFER_MIN)
                # conflict if overlap
                if not (cur + timedelta(minutes=req.duration_min) <= ap.start or cur >= ap_end):
                    slot_ok = False
                    break
            if slot_ok:
                slots.append(Slot(start=cur, end=cur + timedelta(minutes=req.duration_min)))
            cur += step
        return slots

class BookingRequest(BaseModel):
    user_name: str
    phone: str
    patient_id: Optional[str] = None
    modality: Literal["in_person","tele","home_visit"] = "in_person"
    specialty: Optional[str] = None
    provider_id: str
    branch_id: str
    start: datetime
    duration_min: int = 20
    notes: Optional[str] = None

class BookingResponse(BaseModel):
    id: int
    status: Literal["confirmed"]
    start: datetime

@app.post("/booking", response_model=BookingResponse)
def create_booking(req: BookingRequest):
    with SessionLocal() as db:
        # Check conflict
        appts = db.query(Appointment).filter(
            Appointment.provider_id == req.provider_id,
            Appointment.canceled == False,
        ).all()
        start = req.start
        end = start + timedelta(minutes=req.duration_min)
        for ap in appts:
            ap_end = ap.start + timedelta(minutes=ap.duration_min + BOOKING_BUFFER_MIN)
            if not (end <= ap.start or start >= ap_end):
                raise HTTPException(status_code=409, detail="Slot conflict")
        new_ap = Appointment(
            user_name=req.user_name, phone=req.phone, patient_id=req.patient_id,
            modality=req.modality, specialty=req.specialty, provider_id=req.provider_id,
            branch_id=req.branch_id, start=start, duration_min=req.duration_min, notes=req.notes
        )
        db.add(new_ap)
        db.commit()
        db.refresh(new_ap)
        return BookingResponse(id=new_ap.id, status="confirmed", start=new_ap.start)

class CancelRequest(BaseModel):
    id: int

@app.post("/cancel")
def cancel_booking(req: CancelRequest):
    with SessionLocal() as db:
        ap = db.get(Appointment, req.id)
        if not ap or ap.canceled:
            raise HTTPException(status_code=404, detail="Not found")
        ap.canceled = True
        db.commit()
        return {"status": "canceled", "id": ap.id}

# ---- Generic webhook for Inya.ai ----
@app.post("/webhook/inya")
def inya_webhook(payload: Dict[str, Any] = Body(...)):
    action = payload.get("action")
    if action == "check_availability":
        appt = payload.get("appointment", {})
        req = AvailabilityRequest(
            provider_id = appt["provider_id"],
            date = datetime.fromisoformat(appt["start"]).date(),
            duration_min = appt.get("duration_min", 20)
        )
        return {"slots": [s.model_dump() for s in availability(req)]}
    elif action == "create_booking":
        appt = payload.get("appointment", {})
        req = BookingRequest(
            user_name = payload["user"]["name"],
            phone = payload["user"]["phone"],
            patient_id = payload.get("user",{}).get("patient_id"),
            modality = appt.get("modality","in_person"),
            specialty = appt.get("specialty"),
            provider_id = appt["provider_id"],
            branch_id = appt["branch_id"],
            start = datetime.fromisoformat(appt["start"]),
            duration_min = appt.get("duration_min", 20),
            notes = appt.get("notes")
        )
        return create_booking(req)
    elif action == "cancel_booking":
        return cancel_booking(CancelRequest(id=payload["appointment_id"]))
    else:
        raise HTTPException(status_code=400, detail="Unknown action")
