# Architecture

User (Voice/WhatsApp/Web) → Inya.ai Agent (NLU + Dialog + Policy)
→ Webhook Actions → **AstraSchedule API** (FastAPI)
→ Data store / HIS/EMR/FSM / Messaging / Payments

Key flows:
1) Check Availability: Inya → /webhook/inya(action=check_availability) → API computes free slots.
2) Create Booking: Inya → /webhook/inya(action=create_booking) → API reserves and returns confirmation.
3) Cancel Booking: Inya → /webhook/inya(action=cancel_booking) → API marks canceled.

Security:
- OTP verification in channel; minimal PHI in payloads.
- HTTPS + auth on webhook endpoint in production.
- Audit logs in app + Inya transcripts.
