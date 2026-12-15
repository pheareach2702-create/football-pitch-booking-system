from flask import Blueprint, jsonify, request
from datetime import datetime
from bson import ObjectId
from app.db import get_db
from app.utils import roles_required, api_error, serialize

admin_bp = Blueprint("admin", __name__)

@admin_bp.get("/bookings")
@roles_required("staff", "admin")
def daily_bookings():
    day = request.args.get("date", datetime.utcnow().strftime("%Y-%m-%d"))
    docs = get_db().bookings.find({"booking_date": day}).sort([("pitch_name", 1), ("start_time", 1)])
    return jsonify(serialize(list(docs)))

@admin_bp.patch("/bookings/<booking_id>/status")
@roles_required("staff", "admin")
def update_status(booking_id):
    if not ObjectId.is_valid(booking_id):
        return api_error("Invalid booking id")
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in ("confirmed", "cancelled", "completed"):
        return api_error("Status must be confirmed, cancelled or completed")
    db = get_db()
    booking = db.bookings.find_one({"_id": ObjectId(booking_id)})
    if not booking:
        return api_error("Booking not found", 404)
    allowed = {
        "pending": {"confirmed", "cancelled"},
        "confirmed": {"cancelled", "completed"}
    }
    if status not in allowed.get(booking["status"], set()):
        return api_error(f"Cannot change {booking['status']} to {status}", 409)
    db.bookings.update_one({"_id": booking["_id"]}, {"$set": {"status": status, "updated_at": datetime.utcnow()}})
    return jsonify({"message": "Status updated"})

@admin_bp.get("/summary")
@roles_required("admin")
def summary():
    db = get_db()
    pipeline = [
        {"$match": {"status": {"$in": ["confirmed", "completed"]}}},
        {"$group": {"_id": None, "booking_count": {"$sum": 1}, "revenue": {"$sum": "$total_price"}}}
    ]
    result = list(db.bookings.aggregate(pipeline))
    return jsonify(result[0] if result else {"booking_count": 0, "revenue": 0})
