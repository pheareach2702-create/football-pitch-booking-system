from werkzeug.security import generate_password_hash
from pymongo import MongoClient
from dotenv import load_dotenv
import os
load_dotenv()
client=MongoClient(os.getenv("MONGO_URI","mongodb://localhost:27017/"))
db=client[os.getenv("MONGO_DB","football_pitch_booking")]

for name in ("users","pitches","pricing_rules","bookings","payments","booking_locks"):
    db[name].delete_many({})
db.users.insert_many([
 {"name":"Demo Customer","email":"customer@example.com","password_hash":generate_password_hash("Customer123!"),"role":"customer","active":True},
 {"name":"Demo Staff","email":"staff@example.com","password_hash":generate_password_hash("Staff12345!"),"role":"staff","active":True},
 {"name":"Demo Admin","email":"admin@example.com","password_hash":generate_password_hash("Admin12345!"),"role":"admin","active":True}
])
db.pitches.insert_many([
 {"name":"Olympic 5-a-side","surface":"Artificial grass","size":"5-a-side","hourly_rate":15,"opening_time":"06:00","closing_time":"23:00","active":True},
 {"name":"Riverside 7-a-side","surface":"Artificial grass","size":"7-a-side","hourly_rate":25,"opening_time":"07:00","closing_time":"23:00","active":True},
 {"name":"Campus Mini Pitch","surface":"Turf","size":"5-a-side","hourly_rate":10,"opening_time":"06:00","closing_time":"22:00","active":True}
])
db.pricing_rules.insert_one({"name":"default","peak_hours":[{"start":"17:00","end":"22:00"}],"peak_multiplier":1,"weekend_multiplier":1.05})
print("Seed complete.")
print("Customer: customer@example.com / Customer123!")
print("Staff: staff@example.com / Staff12345!")
print("Admin: admin@example.com / Admin12345!")
client.close()
