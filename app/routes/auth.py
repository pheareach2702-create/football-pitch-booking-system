from flask import Blueprint, request, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from app.db import get_db
from app.utils import api_error

auth_bp = Blueprint("auth", __name__)

@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").lower().strip()
    password = data.get("password") or ""
    if len(name) < 2 or "@" not in email or len(password) < 8:
        return api_error("Enter a name, valid email and password of at least 8 characters")
    db = get_db()
    if db.users.find_one({"email": email}):
        return api_error("Email already registered", 409)
    result = db.users.insert_one({
        "name": name, "email": email,
        "password_hash": generate_password_hash(password),
        "role": "customer", "active": True
    })
    session.permanent = True
    session["user"] = {"_id": str(result.inserted_id), "name": name, "email": email, "role": "customer"}
    return jsonify({"user": session["user"]}), 201

@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    db = get_db()
    user = db.users.find_one({"email": (data.get("email") or "").lower().strip(), "active": True})
    if not user or not check_password_hash(user["password_hash"], data.get("password") or ""):
        return api_error("Invalid email or password", 401)
    session.permanent = True
    session["user"] = {"_id": str(user["_id"]), "name": user["name"], "email": user["email"], "role": user["role"]}
    return jsonify({"user": session["user"]})

@auth_bp.post("/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})

@auth_bp.get("/me")
def me():
    return jsonify({"user": session.get("user")})
