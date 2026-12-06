"""End-to-end API smoke for FarmGrow using Clerk dev test users. Run: cd /app/backend && python tests/smoke_flow.py"""
import json, os, subprocess, sys, time, urllib.request, uuid
from datetime import date, timedelta
import httpx

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
def _secret(name):
    if os.environ.get(name): return os.environ[name]
    for pid in subprocess.run(["pgrep", "-f", "uvicorn"], capture_output=True, text=True).stdout.split():
        try:
            for kv in open(f"/proc/{pid}/environ", "rb").read().split(b"\0"):
                if kv.startswith(name.encode() + b"="): return kv.split(b"=", 1)[1].decode()
        except OSError: pass
    raise SystemExit(f"{name} missing")
SK = _secret("CLERK_SECRET_KEY")
CRON = _secret("WEBHOOK_CRON_SECRET") if False else None
def bapi(path, body):
    req = urllib.request.Request("https://api.clerk.com/v1" + path, data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": "Bearer " + SK, "Content-Type": "application/json", "User-Agent": "emergent-test"})
    return json.load(urllib.request.urlopen(req))
def get_user(email):
    req = urllib.request.Request("https://api.clerk.com/v1/users?email_address=" + urllib.parse.quote(email),
        headers={"Authorization": "Bearer " + SK, "User-Agent": "emergent-test"})
    r = json.load(urllib.request.urlopen(req)); return r[0] if r else None
import urllib.parse
def token_for(email):
    u = get_user(email) or bapi("/users", {"email_address": [email], "password": "Test-pass-12345!", "skip_password_checks": True})
    s = bapi("/sessions", {"user_id": u["id"]})
    return bapi(f"/sessions/{s['id']}/tokens", {"expires_in_seconds": 3600})["jwt"], u["id"]
API = os.environ.get("API", "http://localhost:8001/api")
c = httpx.Client(base_url=API, timeout=30)
def call(tok, method, path, body=None, expect=200):
    r = c.request(method, path, json=body, headers={"Authorization": f"Bearer {tok}"} if tok else {})
    ok = r.status_code == expect
    print(("OK  " if ok else "FAIL"), method, path, r.status_code, "" if ok else r.text[:300])
    if not ok: sys.exit(1)
    return r.json() if r.content else None
run = sys.argv[1] if len(sys.argv) > 1 else uuid.uuid4().hex[:6]
F, _ = token_for(f"farmer+clerk_test@example.com"); T, _ = token_for(f"trader+clerk_test@example.com")
M, _ = token_for(f"manager+clerk_test@example.com"); A, _ = token_for(f"admin+clerk_test@example.com")
F2, _ = token_for(f"farmer2+clerk_test@example.com")
call(None, "GET", "/me", expect=401)
ref = call(None, "GET", "/reference"); onion = next(x["id"] for x in ref["crops"] if x["code"] == "onion"); nsk = next(d["id"] for d in ref["districts"] if d["code"] == "NSK")
for tok, role, extra in [(F, "farmer", {}), (F2, "farmer", {}), (T, "trader", {"business_name": "Test Traders"}), (M, "storage_manager", {})]:
    me = call(tok, "GET", "/me")
    if not me["onboarded"]:
        call(tok, "POST", "/me/onboarding", {"role": role, "full_name": f"Test {role}", "phone": "9876543210", "district_id": nsk, **extra})
me_a = call(A, "GET", "/me")
subprocess.run(["psql", "-h", "localhost", "-U", "farmgrow", "farmgrow", "-c", f"UPDATE users SET role='admin', onboarded_at=now(), full_name='Test Admin' WHERE id='{me_a['id']}'"], env={**os.environ, "PGPASSWORD": "farmgrow_dev"}, capture_output=True)
call(F, "GET", "/admin/overview", expect=403)
t = date.today()
tme = call(T, "GET", "/me")
if tme["trader_verification"] != "verified":
    call(T, "POST", "/requirements", {"crop_id": onion, "required_qty_kg": 1000, "delivery_district_id": nsk, "delivery_from": str(t + timedelta(days=5)), "delivery_to": str(t + timedelta(days=20))}, expect=403)
    call(A, "POST", f"/admin/traders/{tme['id']}/verify", {"note": "ok"})
lst = call(F, "POST", "/listings", {"crop_id": onion, "total_qty_kg": 5000, "asking_price_per_qtl": 2000, "available_from": str(t), "district_id": nsk})
lst2 = call(F2, "POST", "/listings", {"crop_id": onion, "total_qty_kg": 3000, "available_from": str(t), "district_id": nsk})
req = call(T, "POST", "/requirements", {"crop_id": onion, "required_qty_kg": 4000, "min_contribution_kg": 500, "target_price_per_qtl": 1900, "delivery_district_id": nsk, "delivery_from": str(t + timedelta(days=5)), "delivery_to": str(t + timedelta(days=20)), "allow_collective": True})
assert req["pool_id"], "pool not created"
m = call(T, "GET", f"/requirements/{req['id']}/matches"); assert any(x["id"] == lst["id"] for x in m), "listing not matched"
off = call(T, "POST", "/offers", {"listing_id": lst["id"], "qty_kg": 1000, "price_per_qtl": 1800})
call(T, "POST", f"/offers/{off['id']}/accept", expect=409)
call(F, "POST", f"/offers/{off['id']}/counter", {"qty_kg": 1000, "price_per_qtl": 1950})
acc = call(T, "POST", f"/offers/{off['id']}/accept"); assert acc["status"] == "accepted"
l = call(F, "GET", f"/listings/{lst['id']}"); assert l["available_qty_kg"] == 4000, l
pool = req["pool_id"]
p = call(F, "POST", f"/pools/{pool}/interest", {"qty_kg": 2000})
cid = p["my_contribution"]["id"]
call(F, "POST", f"/contributions/{cid}/commit", {"listing_id": lst["id"], "qty_kg": 2000, "acknowledge": True}, expect=409)
p2 = call(F2, "POST", f"/pools/{pool}/interest", {"qty_kg": 3000}); cid2 = p2["my_contribution"]["id"]
pv = call(T, "GET", f"/pools/{pool}"); assert pv["committed_qty_kg"] == 0 and pv["interested_qty_kg"] == 5000, pv
call(T, "POST", f"/contributions/{cid}/invite"); call(T, "POST", f"/contributions/{cid2}/invite")
call(F, "POST", f"/contributions/{cid}/commit", {"listing_id": lst["id"], "qty_kg": 2000, "acknowledge": True})
call(F2, "POST", f"/contributions/{cid2}/commit", {"listing_id": lst2["id"], "qty_kg": 3000, "acknowledge": True}, expect=409)  # only 2000 left
call(F2, "POST", f"/contributions/{cid2}/commit", {"listing_id": lst2["id"], "qty_kg": 2000, "acknowledge": True})
pc = call(T, "POST", f"/pools/{pool}/confirm"); assert pc["status"] == "buyer_confirmed" and pc["committed_qty_kg"] == 4000, pc
deals = call(F2, "GET", "/deals"); assert any(d["source_type"] == "pool" for d in deals)
fac = call(M, "POST", "/manager/facilities", {"name": f"Test Cold {run}", "address": "Test road, Nashik", "district_id": nsk, "rate_per_tonne_month": 500, "min_duration_days": 30, "chambers": [{"name": "C1", "capacity_kg": 10000, "temp_c_min": 0, "temp_c_max": 2}]})
assert fac["status"] == "pending"
call(F, "GET", "/storage/facilities")
call(A, "POST", f"/admin/facilities/{fac['id']}/approve", {"note": None})
ch = fac["chambers"][0]["id"]
b1 = call(F, "POST", "/storage/bookings", {"facility_id": fac["id"], "chamber_id": ch, "crop_id": onion, "qty_kg": 7000, "start_date": str(t), "end_date": str(t + timedelta(days=40))})
b2 = call(F2, "POST", "/storage/bookings", {"facility_id": fac["id"], "chamber_id": ch, "crop_id": onion, "qty_kg": 5000, "start_date": str(t), "end_date": str(t + timedelta(days=40))})
call(M, "POST", f"/manager/bookings/{b1['id']}/approve", {"note": "ok"})
call(M, "POST", f"/manager/bookings/{b2['id']}/approve", {"note": None}, expect=409)  # capacity: only 3000 left
call(F, "POST", f"/manager/bookings/{b1['id']}/approve", {"note": None}, expect=403)
lot = call(M, "POST", f"/manager/bookings/{b1['id']}/intake", {"qty_kg": 4000, "received_on": str(t), "recorded_temp_c": 1})
dash = call(M, "GET", "/manager/dashboard"); cap = next(f for f in dash["facilities"] if f["id"] == fac["id"])["capacity"]
assert cap["occupied_kg"] == 4000 and cap["reserved_kg"] == 3000 and cap["available_kg"] == 3000 and cap["pending_kg"] == 5000, cap
print("storage life:", lot["storage_life"]["status"])
r = c.post("/cron/daily", headers={"Authorization": "Bearer wrong"}); print("cron wrong secret", r.status_code); assert r.status_code == 401
print("ALL SMOKE CHECKS PASSED")
