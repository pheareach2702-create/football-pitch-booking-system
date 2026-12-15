from flask import Blueprint, request, jsonify
from bson import ObjectId
from datetime import datetime
from app.db import get_db
from app.utils import login_required, api_error, serialize, current_user, roles_required
from app.services.booking import create_booking

bookings_bp = Blueprint("bookings", __name__)

@bookings_bp.post("")
@login_required
def create():
    try:
        doc = create_booking(get_db(), request.get_json(silent=True) or {}, current_user())
        return jsonify(serialize(doc)), 201
    except ValueError as exc:
        return api_error(str(exc), 409 if "overlaps" in str(exc) else 400)
    except TimeoutError as exc:
        return api_error(str(exc), 503)

@bookings_bp.get("/mine")
@login_required
def mine():
    query = {"user_id": current_user()["_id"]}
    status = request.args.get("status")
    if status:
        if status not in ("pending", "confirmed", "cancelled", "completed"):
            return api_error("Invalid status filter")
        query["status"] = status
    docs = get_db().bookings.find(query).sort("created_at", -1)
    return jsonify(serialize(list(docs)))

@bookings_bp.post("/<booking_id>/cancel")
@login_required
def cancel(booking_id):
    if not ObjectId.is_valid(booking_id):
        return api_error("Invalid booking id")
    db = get_db()
    query = {"_id": ObjectId(booking_id)}
    booking = db.bookings.find_one(query)
    if not booking:
        return api_error("Booking not found", 404)
    user = current_user()
    if booking["user_id"] != user["_id"] and user["role"] not in ("staff", "admin"):
        return api_error("Permission denied", 403)
    if booking["status"] not in ("pending", "confirmed"):
        return api_error("Booking cannot be cancelled")
    if booking["booking_date"] < datetime.utcnow().strftime("%Y-%m-%d"):
        return api_error("Past bookings cannot be cancelled")
    db.bookings.update_one(query, {"$set": {"status": "cancelled", "updated_at": datetime.utcnow()}})
    db.payments.update_one({"booking_id": booking_id}, {"$set": {"status": "void"}})
    return jsonify({"message": "Booking cancelled"})

@bookings_bp.post("/walk-in")
@roles_required("staff", "admin")
def walk_in():
    data = request.get_json(silent=True) or {}
    customer_name = (data.get("customer_name") or "Walk-in customer").strip()
    staff_user = {"_id": current_user()["_id"], "name": current_user()["name"]}
    try:
        doc = create_booking(get_db(), {**data, "customer_name": customer_name}, staff_user, walk_in=True)
        return jsonify(serialize(doc)), 201
    except ValueError as exc:
        return api_error(str(exc), 409 if "overlaps" in str(exc) else 400)
    except TimeoutError as exc:
        return api_error(str(exc), 503)
