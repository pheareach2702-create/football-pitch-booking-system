from datetime import datetime, timedelta

def _minutes(t):
    parsed = datetime.strptime(t, "%H:%M")
    return parsed.hour * 60 + parsed.minute

def calculate_price(db, pitch, booking_date, start_time, end_time):
    start, end = _minutes(start_time), _minutes(end_time)
    if end <= start:
        raise ValueError("End time must be later than start time")
    rules = db.pricing_rules.find_one({"name": "default"}) or {}
    peak_periods = rules.get("peak_hours", [{"start": "17:00", "end": "22:00"}])
    peak_multiplier = float(rules.get("peak_multiplier", 1))
    weekend_multiplier = float(rules.get("weekend_multiplier", 1.05))
    peak_minutes = 0
    for minute in range(start, end):
        if any(_minutes(p["start"]) <= minute < _minutes(p["end"]) for p in peak_periods):
            peak_minutes += 1
    total_minutes = end - start
    off_peak_minutes = total_minutes - peak_minutes
    hourly_rate = float(pitch.get("hourly_rate", 0))
    total = hourly_rate * (off_peak_minutes / 60 + (peak_minutes / 60) * peak_multiplier)
    if datetime.strptime(booking_date, "%Y-%m-%d").weekday() >= 5:
        total *= weekend_multiplier
    return round(total, 2)
