from datetime import datetime, timedelta
from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
import time, uuid

ACTIVE_STATUSES = ("pending", "confirmed")

def overlaps(db, pitch_id, booking_date, start_time, end_time, exclude_id=None):
    query = {
        "pitch_id": pitch_id, "booking_date": booking_date,
        "status": {"$in": list(ACTIVE_STATUSES)},
        "start_time": {"$lt": end_time}, "end_time": {"$gt": start_time}
    }
    if exclude_id:
        query["_id"] = {"$ne": ObjectId(exclude_id)}
    return db.bookings.find_one(query)

def _acquire_lock(db, lock_id, token, timeout_seconds=5):
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        now = datetime.utcnow()
        try:
            doc = db.booking_locks.find_one_and_update(
                {"_id": lock_id, "$or": [{"expires_at": {"$lt": now}}, {"token": token}]},
                {"$set": {"token": token, "expires_at": now + timedelta(seconds=20)}},
                upsert=True, return_document=ReturnDocument.AFTER
            )
            if doc and doc.get("token") == token:
                return True
        except DuplicateKeyError:
            pass
        time.sleep(0.05)
    return False

def with_pitch_day_lock(db, pitch_id, booking_date, callback):
    lock_id, token = f"{pitch_id}:{booking_date}", str(uuid.uuid4())
    if not _acquire_lock(db, lock_id, token):
        raise TimeoutError("Booking service is busy. Please try again.")
    try:
        return callback()
    finally:
        db.booking_locks.delete_one({"_id": lock_id, "token": token})

def create_booking(db, payload, user, walk_in=False):
    pitch_id = payload.get("pitch_id")
    if not isinstance(pitch_id, str) or not ObjectId.is_valid(pitch_id):
        raise ValueError("Invalid pitch_id")
    pitch = db.pitches.find_one({"_id": ObjectId(pitch_id), "active": True})
    if not pitch:
        raise ValueError("Pitch not found or inactive")
    booking_date = payload.get("booking_date")
    start, end = payload.get("start_time"), payload.get("end_time")
    if not booking_date or not start or not end:
        raise ValueError("booking_date, start_time and end_time are required")
    try:
        day = datetime.strptime(booking_date, "%Y-%m-%d").date()
        s, e = datetime.strptime(start, "%H:%M"), datetime.strptime(end, "%H:%M")
    except ValueError:
        raise ValueError("Date must be YYYY-MM-DD and times must be HH:MM")
    if day < datetime.utcnow().date():
        raise ValueError("Bookings cannot be made for a past date")
    if e <= s:
        raise ValueError("End time must be later than start time")
    duration = (e - s).total_seconds() / 3600
    if duration > 6:
        raise ValueError("A booking cannot exceed 6 hours")
    if start < pitch.get("opening_time", "06:00") or end > pitch.get("closing_time", "23:00"):
        raise ValueError("Selected time is outside pitch operating hours")
    from .pricing import calculate_price
    price = calculate_price(db, pitch, booking_date, start, end)

    def insert():
        if overlaps(db, pitch_id, booking_date, start, end):
            raise ValueError("This time overlaps an existing booking")
        now = datetime.utcnow()
        customer_name = payload.get("customer_name") if walk_in else user.get("name")
        doc = {
            "pitch_id": pitch_id, "pitch_name": pitch["name"],
            "user_id": str(user["_id"]), "customer_name": customer_name or "Walk-in customer",
            "booking_date": booking_date, "start_time": start, "end_time": end,
            "total_price": price, "status": "confirmed" if walk_in else "pending",
            "source": "walk_in" if walk_in else "online",
            "created_at": now, "updated_at": now
        }
        result = db.bookings.insert_one(doc)
        db.payments.insert_one({
            "booking_id": str(result.inserted_id), "amount": price,
            "method": "cash" if walk_in else "unpaid",
            "status": "paid" if walk_in else "unpaid", "created_at": now
        })
        doc["_id"] = result.inserted_id
        return doc
    return with_pitch_day_lock(db, pitch_id, booking_date, insert)
