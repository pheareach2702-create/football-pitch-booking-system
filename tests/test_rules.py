from app.services.booking import overlaps
from app.services.pricing import calculate_price

class FakeCollection:
    def __init__(self, docs=None): self.docs=docs or []
    def find_one(self, query):
        for d in self.docs:
            if d.get("name")==query.get("name"): return d
        return None

class FakeDB:
    def __init__(self, rules=None, bookings=None):
        self.pricing_rules=FakeCollection(rules)
        self.bookings=FakeCollection(bookings)

def test_peak_pricing():
    db=FakeDB([{"name":"default","peak_hours":[{"start":"17:00","end":"22:00"}],"peak_multiplier":1.5,"weekend_multiplier":1.0}])
    pitch={"hourly_rate":20}
    assert calculate_price(db,pitch,"2026-12-16","16:00","18:00")==50.0

def test_weekend_multiplier():
    db=FakeDB([{"name":"default","peak_hours":[],"peak_multiplier":1.25,"weekend_multiplier":1.1}])
    assert calculate_price(db,{"hourly_rate":20},"2026-12-19","10:00","11:00")==22.0

def test_overlap_query_shape():
    db=FakeDB(bookings=[{"pitch_id":"p1","booking_date":"2026-12-20","status":"confirmed","start_time":"18:00","end_time":"19:00"}])
    assert overlaps(db,"p1","2026-12-20","18:30","19:30") is not None
    assert overlaps(db,"p1","2026-12-20","19:00","20:00") is None
