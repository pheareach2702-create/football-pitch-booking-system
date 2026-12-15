from flask import Blueprint, request, jsonify
from bson import ObjectId
from app.db import get_db
from app.utils import serialize, api_error, valid_date, valid_time
from app.services.pricing import calculate_price

pitches_bp = Blueprint("pitches", __name__)

@pitches_bp.get("")
def list_pitches():
    return jsonify(serialize(list(get_db().pitches.find({"active": True}).sort("name", 1))))

@pitches_bp.get("/<pitch_id>/availability")
def availability(pitch_id):
    date = request.args.get("date")
    if not ObjectId.is_valid(pitch_id) or not valid_date(date):
        return api_error("Valid pitch id and date=YYYY-MM-DD are required")
    db = get_db()
    pitch = db.pitches.find_one({"_id": ObjectId(pitch_id), "active": True})
    if not pitch:
        return api_error("Pitch not found", 404)
    bookings = list(db.bookings.find(
        {"pitch_id": pitch_id, "booking_date": date, "status": {"$in": ["pending", "confirmed"]}},
        {"start_time": 1, "end_time": 1, "status": 1}
    ).sort("start_time", 1))
    return jsonify({"pitch_id": pitch_id, "date": date, "bookings": serialize(bookings),
                    "opening_time": pitch.get("opening_time", "06:00"),
                    "closing_time": pitch.get("closing_time", "23:00")
                })

@pitches_bp.post("/quote")
def quote():
    data = request.get_json(silent=True) or {}
    if not ObjectId.is_valid(data.get("pitch_id", "")) or not valid_date(data.get("booking_date")):
        return api_error("Invalid pitch id or booking date")
    if not valid_time(data.get("start_time")) or not valid_time(data.get("end_time")):
        return api_error("Times must use HH:MM")
    db = get_db()
    pitch = db.pitches.find_one({"_id": ObjectId(data["pitch_id"]), "active": True})
    if not pitch:
        return api_error("Pitch not found", 404)
    try:
        price = calculate_price(db, pitch, data["booking_date"], data["start_time"], data["end_time"])
        return jsonify({"total_price": price, "currency": "USD"})
    except ValueError as exc:
        return api_error(str(exc))
