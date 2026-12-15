from functools import wraps
from flask import session, jsonify, request
from datetime import date
import re

def api_error(message, code=400):
    return jsonify({"error": message}), code

def current_user():
    return session.get("user")

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            return api_error("Authentication required", 401)
        return fn(*args, **kwargs)
    return wrapper

def roles_required(*roles):
    def deco(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user().get("role") not in roles:
                return api_error("Permission denied", 403)
            return fn(*args, **kwargs)
        return wrapper
    return deco

def valid_time(value):
    return isinstance(value, str) and bool(re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value))

def valid_date(value):
    try:
        date.fromisoformat(value)
        return isinstance(value, str) and len(value) == 10
    except (ValueError, TypeError):
        return False

def serialize(doc):
    if doc is None:
        return None
    if isinstance(doc, list):
        return [serialize(x) for x in doc]
    result = dict(doc)
    if "_id" in result:
        result["_id"] = str(result["_id"])
    for key, value in list(result.items()):
        if hasattr(value, "isoformat"):
            result[key] = value.isoformat()
    return result

def require_json():
    if not request.is_json:
        return None
    return request.get_json(silent=True) or {}
