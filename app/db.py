from pymongo import MongoClient, ASCENDING, DESCENDING
from flask import current_app, g

def get_db():
    if "mongo_db" not in g:
        client = MongoClient(current_app.config["MONGO_URI"], serverSelectionTimeoutMS=5000)
        g.mongo_client = client
        g.mongo_db = client[current_app.config["MONGO_DB"]]
    return g.mongo_db

def init_db(app):
    @app.teardown_appcontext
    def close_db(_error=None):
        client = g.pop("mongo_client", None)
        if client:
            client.close()

    with app.app_context():
        db = get_db()
        db.users.create_index([("email", ASCENDING)], unique=True)
        db.pitches.create_index([("active", ASCENDING)])
        db.bookings.create_index([
            ("pitch_id", ASCENDING), ("booking_date", ASCENDING),
            ("status", ASCENDING), ("start_time", ASCENDING), ("end_time", ASCENDING)
        ])
        db.bookings.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
        db.bookings.create_index([("booking_date", ASCENDING), ("status", ASCENDING)])
        db.payments.create_index([("booking_id", ASCENDING)], unique=True)
        db.pricing_rules.create_index([("name", ASCENDING)], unique=True)
        db.booking_locks.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
