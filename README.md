# Football Pitch Booking System — Complete Academic Practicum Project

This is a Flask + MongoDB implementation with a responsive browser interface, REST API, role-based access, dynamic pricing, booking conflict protection, sample data, and starter automated tests.

## 1. Requirements

- Python 3.10+
- MongoDB Community Server 6+ or MongoDB Atlas
- A modern browser

## 2. Install and run (Windows)

1. Extract the ZIP.
2. Open the extracted folder in VS Code.
3. Open Terminal and run:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

4. Ensure MongoDB is running. For local MongoDB, the default URI is `mongodb://localhost:27017/`.
5. Seed demo records:

```powershell
python scripts/seed.py
```

6. Start Flask:

```powershell
python run.py
```

7. Visit `http://127.0.0.1:5000`.

macOS/Linux activation: `source .venv/bin/activate`; copy environment file with `cp .env.example .env`.

## 3. Demo users

| Role ----| Email ---------------| Password     |
|----------|----------------------|--------------|
| Customer | customer@example.com | Customer123! |
| Staff    | staff@example.com    | Staff12345!  |
| Admin    | admin@example.com    | Admin12345!  |

Demo credentials are local-only. Change them before any deployment. Public registration always creates the `customer` role; never accept a role from the registration form.

## 4. Architecture

```text
Browser (HTML/CSS/Vanilla JS)
        |
        | Fetch API / JSON / session cookie
        v
Flask routes (auth, pitches, bookings, admin)
        |
        v
Services (booking rules, price calculation)
        |
        v
PyMongo repository/database access
        |
        v
MongoDB collections and indexes
```

- `app/routes/`: HTTP endpoints and access control.
- `app/services/`: business rules, overlap check, pricing and lock.
- `app/db.py`: MongoDB connection lifecycle and indexes.
- `app/templates/`: HTML pages.
- `app/static/`: CSS and browser JavaScript.
- `scripts/seed.py`: local demo data.
- `tests/`: automated unit-level rule tests.

The concrete implementation uses Flask. Django mapping: Flask Blueprints correspond to Django app URL/view modules; service functions and MongoDB repository patterns can be retained; templates and static assets can also be retained. Django's built-in ORM is relational, so use PyMongo or MongoEngine for MongoDB.

## 5. Database design

### users
```json
{"name":"Demo Customer","email":"customer@example.com","password_hash":"Werkzeug password hash","role":"customer","active":true}
```
Unique index: `email`. Roles: `customer`, `staff`, `admin`.

### pitches
```json
{"name":"Olympic 5-a-side","surface":"Artificial grass","size":"5-a-side","hourly_rate":25,"opening_time":"06:00","closing_time":"23:00","active":true}
```

### pricing_rules
```json
{"name":"default","peak_hours":[{"start":"17:00","end":"22:00"}],"peak_multiplier":1.25,"weekend_multiplier":1.10}
```

### bookings
```json
{"pitch_id":"<pitch ObjectId as string>","user_id":"<user id>","pitch_name":"Olympic 5-a-side","customer_name":"Demo Customer","booking_date":"2026-12-20","start_time":"18:00","end_time":"19:00","total_price":31.25,"status":"pending","source":"online"}
```

### payments
```json
{"booking_id":"<booking id>","amount":31.25,"method":"unpaid","status":"unpaid"}
```

Additional `booking_locks` collection provides short-lived per-pitch/per-date lease locks.

## 6. Indexing strategy

- `users.email`: unique lookup and duplicate-account prevention.
- `bookings(pitch_id, booking_date, status, start_time, end_time)`: availability and overlap queries.
- `bookings(user_id, created_at desc)`: customer booking history.
- `bookings(booking_date, status)`: staff daily schedule.
- `payments.booking_id`: unique payment record per booking.
- `booking_locks.expires_at`: TTL cleanup for expired lock documents.

## 7. API reference

All API bodies and responses use JSON. Login is session-cookie based.

| Method | Endpoint | Permission | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | Public | Register customer |
| POST | `/api/auth/login` | Public | Sign in |
| POST | `/api/auth/logout` | Signed-in | Sign out |
| GET | `/api/auth/me` | Public | Current user |
| GET | `/api/pitches` | Public | Active pitches |
| GET | `/api/pitches/<id>/availability?date=YYYY-MM-DD` | Public | Booked intervals |
| POST | `/api/pitches/quote` | Public | Price quote |
| POST | `/api/bookings` | Customer | Create pending booking |
| GET | `/api/bookings/mine` | Customer | Own bookings; optional status filter |
| POST | `/api/bookings/<id>/cancel` | Owner/staff/admin | Cancel booking |
| POST | `/api/bookings/walk-in` | Staff/admin | Create confirmed cash walk-in |
| GET | `/api/admin/bookings?date=YYYY-MM-DD` | Staff/admin | Daily schedule |
| PATCH | `/api/admin/bookings/<id>/status` | Staff/admin | Confirm/cancel/complete |
| GET | `/api/admin/summary` | Admin | Revenue summary |
| GET | `/health` | Public | App/database health |

## 8. Business rules

- Booking time is represented as a same-day half-open interval `[start, end)`.
- Conflict formula: `existing.start_time < requested.end_time AND existing.end_time > requested.start_time`.
- Therefore adjacent bookings (18:00–19:00 and 19:00–20:00) are valid; partially overlapping bookings are rejected.
- `pending` and `confirmed` bookings reserve a slot. `cancelled` and `completed` do not.
- Online booking starts as `pending`; walk-in starts as `confirmed`.
- Booking must be in the future, fit within pitch operating hours, have positive duration, and be no longer than six hours.
- Price is calculated on the server using minute-level peak overlap and weekend multiplier. Browser prices are never trusted.
- Cancellation is limited to the booking owner or staff/admin, and past bookings cannot be cancelled.
- Staff can confirm pending bookings and update eligible statuses.

## 9. Concurrency and double-booking

A read-then-insert without coordination is unsafe: two simultaneous requests could both read “available” before either inserts. This project uses a short-lived MongoDB lease lock keyed by `pitch_id + booking_date`; the lock is acquired before the overlap query and insert. The overlap check is repeated on the server at submission time.

For a high-traffic production system, use a replica set and MongoDB transactions, robust lock renewal/fencing tokens, idempotency keys, retry handling, and monitoring. The included lease is an educational concurrency-control approach, not a substitute for a fully audited distributed reservation service.

## 10. Testing

Run:

```bash
pytest -q
```

Manual scenarios:
1. Customer registers and signs in.
2. Create 18:00–19:00 for a pitch/date.
3. Attempt 18:30–19:30 on same pitch/date: must return conflict.
4. Attempt 19:00–20:00: must be allowed.
5. Submit end time earlier than start: must be rejected.
6. Call booking creation while logged out: HTTP 401.
7. Customer calls walk-in endpoint: HTTP 403.
8. Staff walk-in overlaps a customer booking: rejected.
9. Customer A tries to cancel Customer B's booking: HTTP 403.
10. Cancel an upcoming booking and rebook the same interval.
11. Admin reads `/api/admin/summary`.
12. Try a past date and a time outside operating hours.

## 11. Practicum defense questions

**Q: Why MongoDB?**  
A: It stores booking and operational data as flexible BSON documents. This fits a small evolving MVP; a relational database may be preferable for stronger relational constraints and complex financial reporting.

**Q: How do you prevent double bookings?**  
A: The server acquires a per-pitch/day database lease, checks interval overlap, and inserts while holding the lease. It does not trust the browser's availability result.

**Q: Explain the overlap formula.**  
A: Two intervals overlap when the existing start is before the requested end and the existing end is after the requested start. The half-open interval convention allows back-to-back bookings.

**Q: Why hash passwords?**  
A: The database stores a salted password hash, not plaintext. The server verifies the entered password against the hash.

**Q: What does role-based access control do?**  
A: Customers manage their own bookings, staff manage schedules and walk-ins, and admins access revenue summaries.

**Q: Why calculate price on the backend?**  
A: A browser can be modified. The backend is the trusted source for price and booking validation.

**Q: Why can availability change after the page loads?**  
A: Availability is a snapshot. Another customer may book before submission, so the backend checks again during booking creation.

**Q: What would you add before production?**  
A: CSRF protection, HTTPS-only secure cookies, rate limiting, audit logs, verified staff provisioning, real payment gateway, timezone policy, monitoring, backups, integration tests and a stronger transaction/locking design.

## 12. Important production limitations

This is a full academic MVP, not a live payment platform. It does not charge cards or send SMS/email notifications. Configure `SESSION_COOKIE_SECURE=true` behind HTTPS, use a strong secret key, add CSRF protection for cookie-authenticated state-changing requests, restrict staff account provisioning, and never expose MongoDB to the public internet. The seed script deletes demo collections and must only be run against a disposable development database.
