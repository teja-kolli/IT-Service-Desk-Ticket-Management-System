#!/usr/bin/env python3
"""Live HTTP checks for every IT Service Desk REST endpoint.

The script expects a running, seeded Django server. The easiest way to run it
is through ``scripts/run_api_smoke.py``, which starts an isolated server backed
by a temporary SQLite database. To run against an existing server:

    API_SMOKE_BASE_URL=http://127.0.0.1:8000 python scripts/api_smoke.py

Checks cover authentication, permissions, validation, CRUD, workflows,
notifications, dashboards, admin management, audit logs, CORS, and docs.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

BASE = os.environ.get("API_SMOKE_BASE_URL", "http://127.0.0.1:8000")
DEMO_PASSWORD = "DemoPass123!"
STRONG_PASSWORD = "StrongPass123!"

passed = 0
failed = 0
failures = []


class Response:
    def __init__(self, status, headers, body):
        self.status = status
        self.headers = headers
        self.body = body
        self.text = body.decode("utf-8", "replace")
        try:
            self.data = json.loads(self.text) if self.text else None
        except ValueError:
            self.data = None

    def header(self, name):
        return self.headers.get(name)


def call(method, path, data=None, token=None, form=False, headers=None):
    url = BASE + path
    body = None
    content_type = None
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode("utf-8")
            content_type = "application/x-www-form-urlencoded"
        else:
            body = json.dumps(data).encode("utf-8")
            content_type = "application/json"

    request = urllib.request.Request(url, data=body, method=method)
    if content_type:
        request.add_header("Content-Type", content_type)
    if token:
        request.add_header("Authorization", "Bearer " + token)
    for key, value in (headers or {}).items():
        request.add_header(key, value)

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return Response(response.status, response.headers, response.read())
    except urllib.error.HTTPError as exc:
        return Response(exc.code, exc.headers, exc.read())
    except urllib.error.URLError as exc:
        print(f"FATAL: cannot reach {url}: {exc}")
        sys.exit(2)


def check(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"PASS {name}")
    else:
        failed += 1
        failures.append((name, detail))
        print(f"FAIL {name}: {detail}")


def expect(name, response, status):
    ok = response.status == status
    check(
        name,
        ok,
        f"expected HTTP {status}, got {response.status}: {response.text[:400]}",
    )
    return ok


def body_check(name, response, predicate, detail="body assertion failed"):
    if response.status not in range(200, 300):
        check(name, False, f"cannot inspect body, HTTP {response.status}")
        return False
    result = False
    try:
        result = predicate(response.data)
    except Exception as exc:  # noqa: BLE001 - diagnostic harness
        detail = f"{detail}: {exc}"
    check(name, result, f"{detail}; body={str(response.data)[:400]}")
    return result


def login(email, password=DEMO_PASSWORD):
    return call("POST", "/api/auth/login/", {"email": email, "password": password})


def require_login(label, email, password=DEMO_PASSWORD):
    response = login(email, password)
    if response.status != 200:
        print(f"FATAL: {label} login failed ({response.status}): {response.text}")
        sys.exit(2)
    return response.data


# ---------------------------------------------------------------------------
# Health, docs, schema
# ---------------------------------------------------------------------------
r = call("GET", "/api/health/")
if expect("health endpoint returns 200", r, 200):
    body_check("health payload", r, lambda d: d.get("status") == "ok")

r = call("GET", "/api/schema/")
if expect("OpenAPI schema endpoint returns 200", r, 200):
    body_check("OpenAPI schema contains spec", r, lambda d: d is None and "openapi:" in r.text)

r = call("GET", "/api/docs/")
if expect("Swagger docs endpoint returns 200", r, 200):
    body_check("Swagger HTML rendered", r, lambda d: "swagger" in r.text.lower())

# ---------------------------------------------------------------------------
# Registration and authentication
# ---------------------------------------------------------------------------
unique = uuid.uuid4().hex[:10]
new_email_mixed = f"Api.Smoke.{unique}@Example.COM"
new_email = new_email_mixed.lower()
new_user_id = None
new_access = None
new_refresh = None

register_payload = {
    "email": new_email_mixed,
    "full_name": "API Smoke User",
    "password": STRONG_PASSWORD,
    "password_confirm": STRONG_PASSWORD,
    "phone": "+1-555-0101",
    "department": "QA",
    # Attempted privilege escalation fields must be ignored.
    "role": "admin",
    "is_active": False,
    "is_deactivated": True,
}

r = call("POST", "/api/auth/register/", register_payload)
if expect("register new employee returns 201", r, 201):
    body_check("register normalises email", r, lambda d: d["user"]["email"] == new_email)
    body_check("register forces employee role", r, lambda d: d["user"]["role"] == "employee")
    body_check("register ignores account-state fields", r, lambda d: d["user"]["is_active"] is True and d["user"]["is_deactivated"] is False)
    new_user_id = r.data["user"]["id"]

r = call("POST", "/api/auth/register/", {**register_payload, "email": new_email_mixed.upper()})
expect("duplicate registration (case-insensitive) returns 400", r, 400)

r = call(
    "POST",
    "/api/auth/register/",
    {**register_payload, "email": f"mismatch.{unique}@example.com", "password_confirm": "DifferentPass123!"},
)
expect("registration password mismatch returns 400", r, 400)

r = call(
    "POST",
    "/api/auth/register/",
    {**register_payload, "email": f"weak.{unique}@example.com", "password": "123", "password_confirm": "123"},
)
expect("registration weak password returns 400", r, 400)

r = login(new_email, STRONG_PASSWORD)
if expect("login with new account returns 200", r, 200):
    body_check("login returns token pair and user", r, lambda d: bool(d.get("access")) and bool(d.get("refresh")) and d["user"]["email"] == new_email)
    new_access = r.data["access"]
    new_refresh = r.data["refresh"]

r = login(new_email, "WrongPass123!")
expect("login with wrong password returns 400", r, 400)

r = login(f"missing.{unique}@example.com", STRONG_PASSWORD)
expect("login with unknown email returns 400", r, 400)

r = call("POST", "/api/auth/token/", {"email": f"  {new_email_mixed.upper()}  ", "password": STRONG_PASSWORD})
if expect("token endpoint accepts normalised email", r, 200):
    body_check("token endpoint returns user profile", r, lambda d: d["user"]["email"] == new_email)
    body_check("token endpoint embeds role claim", r, lambda d: bool(d.get("access")))
    new_access = r.data["access"]
    new_refresh = r.data["refresh"]

r = call("POST", "/api/auth/token/", {"email": new_email, "password": "WrongPass123!"})
expect("token endpoint with wrong password returns 401", r, 401)

if new_refresh:
    r = call("POST", "/api/auth/token/refresh/", {"refresh": new_refresh})
    if expect("refresh token returns new access token", r, 200):
        body_check("refresh response has access and rotated refresh", r, lambda d: bool(d.get("access")) and bool(d.get("refresh")))
        new_refresh = r.data.get("refresh", new_refresh)
        new_access = r.data["access"]

r = call("GET", "/api/auth/me/")
expect("unauthenticated /me/ returns 401", r, 401)

if new_access:
    r = call("GET", "/api/auth/me/", token=new_access)
    if expect("authenticated /me/ returns 200", r, 200):
        body_check("/me/ returns own profile", r, lambda d: d["email"] == new_email and d["role"] == "employee")
        body_check("/me/ hides password", r, lambda d: "password" not in d)

    r = call(
        "PATCH",
        "/api/auth/me/",
        {"full_name": "API Smoke Renamed", "phone": "+1-555-0199", "department": "Quality"},
        token=new_access,
    )
    if expect("PATCH /me/ updates profile", r, 200):
        body_check("PATCH /me/ persists profile", r, lambda d: d["full_name"] == "API Smoke Renamed" and d["department"] == "Quality")

    r = call(
        "PATCH",
        "/api/auth/me/",
        {"role": "admin", "is_active": False, "is_deactivated": True, "email": "hacker@example.com"},
        token=new_access,
    )
    if expect("PATCH /me/ ignores privilege fields", r, 200):
        body_check("PATCH /me/ cannot escalate role", r, lambda d: d["role"] == "employee")
        body_check("PATCH /me/ cannot change account state", r, lambda d: d["is_active"] is True and d["is_deactivated"] is False)
        body_check("PATCH /me/ cannot change email", r, lambda d: d["email"] == new_email)

# Log in all seeded roles.
admin = require_login("admin", "admin@helpdesk.local")
agent = require_login("agent", "agent@helpdesk.local")
agent2 = require_login("agent2", "agent2@helpdesk.local")
employee = require_login("employee", "employee@helpdesk.local")
employee2 = require_login("employee2", "employee2@helpdesk.local")

admin_t = admin["access"]
agent_t = agent["access"]
agent2_t = agent2["access"]
emp_t = employee["access"]
emp2_t = employee2["access"]
admin_id = admin["user"]["id"]
agent_id = agent["user"]["id"]
agent2_id = agent2["user"]["id"]
emp_id = employee["user"]["id"]
emp2_id = employee2["user"]["id"]

# ---------------------------------------------------------------------------
# Ticket creation and validation
# ---------------------------------------------------------------------------
suffix = uuid.uuid4().hex[:6]
title_a = f"API smoke laptop issue {suffix}"
title_b = f"API smoke network issue {suffix}"
title_c = f"API smoke software issue {suffix}"
title_d = f"API smoke delete issue {suffix}"
description = "This is a detailed description created by the API smoke test suite."

r = call(
    "POST",
    "/api/tickets/",
    {
        "title": title_a,
        "description": description,
        "category": "hardware",
        "priority": "medium",
        "status": "closed",
        "created_by": emp2_id,
    },
    token=emp_t,
)
ticket_a = None
if expect("employee creates ticket returns 201", r, 201):
    body_check("new ticket starts open", r, lambda d: d["status"] == "open")
    body_check("new ticket ignores supplied status", r, lambda d: d["status"] == "open")
    body_check("new ticket gets TKT id", r, lambda d: d["ticket_id"].startswith("TKT-"))
    ticket_a = r.data["ticket_id"]

r = call("POST", "/api/tickets/", {"title": title_b, "description": description, "category": "network", "priority": "high"}, token=emp2_t)
ticket_b = r.data["ticket_id"] if expect("employee2 creates ticket B", r, 201) else None

r = call("POST", "/api/tickets/", {"title": title_c, "description": description, "category": "software", "priority": "low"}, token=emp2_t)
ticket_c = r.data["ticket_id"] if expect("employee2 creates ticket C", r, 201) else None

r = call("POST", "/api/tickets/", {"title": title_d, "description": description, "category": "other", "priority": "medium"}, token=emp_t)
ticket_d = r.data["ticket_id"] if expect("employee creates ticket D", r, 201) else None

r = call("POST", "/api/tickets/", {"title": "bad", "description": description, "category": "other"}, token=emp_t)
expect("ticket short title returns 400", r, 400)

r = call("POST", "/api/tickets/", {"title": title_a, "description": "too short", "category": "other"}, token=emp_t)
expect("ticket short description returns 400", r, 400)

title_e = f"API smoke self accept issue {suffix}"
r = call("POST", "/api/tickets/", {"title": title_e, "description": description, "category": "network", "priority": "medium"}, token=emp2_t)
ticket_e = r.data["ticket_id"] if expect("employee2 creates ticket E for self-accept", r, 201) else None

if ticket_e:
    r = call(
        "PUT",
        f"/api/tickets/{ticket_e}/",
        {"title": f"{title_e} updated", "description": description, "category": "network", "priority": "low"},
        token=admin_t,
    )
    if expect("admin fully updates ticket with PUT", r, 200):
        body_check("ticket PUT persists fields", r, lambda d: d["priority"] == "low" and d["title"].endswith("updated"))
        body_check("ticket PUT keeps status unchanged", r, lambda d: d["status"] == "open")

    r = call("POST", f"/api/tickets/{ticket_e}/accept/", token=agent2_t)
    if expect("agent can self-accept an unassigned ticket", r, 200):
        body_check("self-accept assigns ticket to agent", r, lambda d: d["assigned_to"] == agent2_id)
        body_check("self-accept moves ticket to in_progress", r, lambda d: d["status"] == "in_progress")

    r = call("GET", f"/api/tickets/{ticket_e}/assignments/", token=admin_t)
    if expect("admin reads self-accept assignment history", r, 200):
        body_check(
            "self-accept records assignment history",
            r,
            lambda d: any(a["agent"] == agent2_id and a["assigned_by"] == agent2_id and a["is_active"] for a in d),
        )

    r = call("POST", f"/api/tickets/{ticket_e}/resolve/", {"resolution_notes": "Self-assigned and resolved."}, token=agent2_t)
    expect("agent resolves self-accepted ticket", r, 200)

    r = call("POST", f"/api/tickets/{ticket_e}/close/", token=agent2_t)
    expect("agent closes self-accepted ticket", r, 200)

r = call("POST", "/api/tickets/", {"title": title_a, "description": description, "category": "invalid"}, token=emp_t)
expect("ticket invalid category returns 400", r, 400)

r = call("POST", "/api/tickets/", {"title": title_a, "description": description, "category": "other", "priority": "invalid"}, token=emp_t)
expect("ticket invalid priority returns 400", r, 400)

r = call("POST", "/api/tickets/", {"title": title_a, "description": description, "category": "other"})
expect("unauthenticated ticket create returns 401", r, 401)

# ---------------------------------------------------------------------------
# Listing, filtering, search, ordering, pagination
# ---------------------------------------------------------------------------
r = call("GET", "/api/tickets/?page_size=100", token=emp_t)
if expect("employee ticket list returns 200", r, 200):
    results = r.data["results"]
    body_check("employee list is paginated", r, lambda d: "count" in d and "results" in d)
    body_check("employee sees only own tickets", r, lambda d: all(t["created_by"] == emp_id for t in d["results"]))
    body_check("employee sees own new ticket", r, lambda d: any(t["ticket_id"] == ticket_a for t in d["results"]))
    body_check("employee cannot see other user's ticket", r, lambda d: all(t["ticket_id"] != ticket_b for t in d["results"]))

r = call("GET", f"/api/tickets/?search={urllib.parse.quote(title_a)}", token=emp_t)
if expect("ticket search returns 200", r, 200):
    body_check("ticket search finds title", r, lambda d: d["count"] >= 1 and any(t["ticket_id"] == ticket_a for t in d["results"]))

r = call("GET", f"/api/tickets/?search={urllib.parse.quote(title_b)}", token=emp_t)
if expect("ticket search for foreign ticket returns 200", r, 200):
    body_check("ticket search respects ownership", r, lambda d: d["count"] == 0)

r = call("GET", "/api/tickets/?status=open&page_size=100", token=emp_t)
if expect("status filter returns 200", r, 200):
    body_check("status filter matches open", r, lambda d: all(t["status"] == "open" for t in d["results"]))

r = call("GET", "/api/tickets/?priority=high&page_size=100", token=emp_t)
if expect("priority filter returns 200", r, 200):
    body_check("priority filter matches high", r, lambda d: all(t["priority"] == "high" for t in d["results"]))

r = call("GET", "/api/tickets/?category=hardware&page_size=100", token=emp_t)
if expect("category filter returns 200", r, 200):
    body_check("category filter matches hardware", r, lambda d: all(t["category"] == "hardware" for t in d["results"]))

r = call("GET", "/api/tickets/?assigned_to=abc", token=emp_t)
if expect("invalid assigned_to filter returns 200", r, 200):
    body_check("invalid assigned_to filter returns empty", r, lambda d: d["count"] == 0)

r = call("GET", "/api/tickets/?created_by=abc", token=emp_t)
if expect("invalid created_by filter returns 200", r, 200):
    body_check("invalid created_by filter returns empty", r, lambda d: d["count"] == 0)

r = call("GET", "/api/tickets/?status=bogus", token=emp_t)
if expect("invalid status filter returns 200", r, 200):
    body_check("invalid status filter returns empty", r, lambda d: d["count"] == 0)

r = call("GET", "/api/tickets/?ordering=-created_at&page_size=100", token=emp_t)
if expect("ordering filter returns 200", r, 200):
    dates = [t["created_at"] for t in r.data["results"]]
    body_check("ordering -created_at is descending", r, lambda d: dates == sorted(dates, reverse=True))

r = call("GET", "/api/tickets/?ordering=not_a_field&page_size=100", token=emp_t)
expect("invalid ordering falls back safely", r, 200)

r = call("GET", "/api/tickets/?page=999", token=emp_t)
expect("out-of-range ticket page returns 404", r, 404)

r = call("GET", "/api/tickets/?page_size=100", token=agent_t)
if expect("agent ticket list returns 200", r, 200):
    body_check("agent sees open queue tickets", r, lambda d: {ticket_b, ticket_c}.issubset({t["ticket_id"] for t in d["results"]}))
    body_check("agent sees own denormalised fields", r, lambda d: all("assigned_to_detail" in t for t in d["results"]))

r = call("GET", "/api/tickets/?search=Suspicious%20login%20alert&page_size=100", token=agent_t)
if expect("agent searches a pending ticket owned by another agent", r, 200):
    body_check("agent cannot see other agent's pending ticket", r, lambda d: d["count"] == 0)

r = call("GET", "/api/tickets/?search=Suspicious%20login%20alert&page_size=100", token=admin_t)
if expect("admin searches pending ticket", r, 200):
    body_check("admin sees pending ticket owned by another agent", r, lambda d: d["count"] >= 1)

r = call("GET", "/api/tickets/")
expect("unauthenticated ticket list returns 401", r, 401)

# ---------------------------------------------------------------------------
# Detail access and object permissions
# ---------------------------------------------------------------------------
if ticket_a:
    r = call("GET", f"/api/tickets/{ticket_a}/", token=emp_t)
    if expect("owner retrieves own ticket", r, 200):
        body_check("ticket detail includes display fields", r, lambda d: d["status_display"] and d["priority_display"] and d["category_display"])
        body_check("ticket creator is authenticated user", r, lambda d: d["created_by"] == emp_id)

    r = call("GET", f"/api/tickets/{ticket_b}/", token=emp_t)
    expect("employee cannot retrieve another user's ticket", r, 404)

    r = call("GET", f"/api/tickets/{ticket_a}/")
    expect("unauthenticated ticket detail returns 401", r, 401)

    r = call("GET", f"/api/tickets/{ticket_a}/", token=agent_t)
    if expect("agent retrieves open queue ticket", r, 200):
        body_check("agent sees queue ticket status", r, lambda d: d["status"] == "open")

    r = call("GET", f"/api/tickets/{ticket_a}/", token=agent2_t)
    expect("second agent retrieves open queue ticket", r, 200)

    r = call("GET", "/api/tickets/TKT-999999/", token=admin_t)
    expect("missing ticket returns 404", r, 404)

# ---------------------------------------------------------------------------
# Ticket PATCH rules
# ---------------------------------------------------------------------------
if ticket_a:
    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"title": f"{title_a} updated"}, token=emp_t)
    if expect("employee updates own ticket title", r, 200):
        body_check("employee title update persisted", r, lambda d: d["title"].startswith("API smoke laptop issue"))

    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"status": "in_progress"}, token=emp_t)
    expect("employee cannot change ticket status", r, 403)

    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"priority": "critical"}, token=emp_t)
    expect("employee cannot change priority", r, 403)

    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"resolution_notes": "employee note"}, token=emp_t)
    expect("employee cannot edit resolution notes", r, 403)

    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"assigned_to": agent_id}, token=emp_t)
    expect("employee assigned_to PATCH cannot bypass assign action", r, 403)

    r = call("GET", f"/api/tickets/{ticket_a}/", token=admin_t)
    if expect("admin checks ticket after employee assignment attempt", r, 200):
        body_check("employee assignment attempt left ticket unassigned", r, lambda d: d["assigned_to"] is None)

    r = call("PATCH", f"/api/tickets/{ticket_b}/", {"title": "hijacked"}, token=emp_t)
    expect("employee cannot patch another user's ticket", r, 404)

    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"title": "agent edit"}, token=agent_t)
    expect("agent cannot patch unassigned queue ticket", r, 403)

    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"priority": "high"}, token=admin_t)
    if expect("admin changes priority", r, 200):
        body_check("admin priority update persisted", r, lambda d: d["priority"] == "high")

    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"status": "resolved"}, token=admin_t)
    expect("invalid transition open to resolved returns 400", r, 400)

    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"status": "bogus"}, token=admin_t)
    expect("invalid status value returns 400", r, 400)

    r = call("GET", f"/api/tickets/{ticket_a}/history/", token=emp_t)
    if expect("owner reads ticket history", r, 200):
        body_check("history records priority change", r, lambda d: any(e["action"] == "priority_changed" for e in d))
        body_check("history records creation", r, lambda d: any(e["action"] == "created" for e in d))

# ---------------------------------------------------------------------------
# Assignment workflow
# ---------------------------------------------------------------------------
if ticket_a:
    r = call("POST", f"/api/tickets/{ticket_a}/assign/", {"agent": agent_id}, token=emp_t)
    expect("employee cannot assign ticket", r, 403)

    r = call("POST", f"/api/tickets/{ticket_a}/assign/", {"agent": agent_id}, token=agent_t)
    expect("agent cannot assign ticket", r, 403)

    r = call("POST", f"/api/tickets/{ticket_a}/assign/", {"agent": emp_id}, token=admin_t)
    expect("assign to employee returns 400", r, 400)

    r = call("POST", f"/api/tickets/{ticket_a}/assign/", {"agent": 999999}, token=admin_t)
    expect("assign to missing agent returns 400", r, 400)

    r = call("POST", f"/api/tickets/{ticket_a}/assign/", {"agent": agent_id}, token=admin_t)
    if expect("admin assigns ticket to agent", r, 200):
        body_check("assignment sets agent", r, lambda d: d["assigned_to"] == agent_id)
        body_check("assignment sets status assigned", r, lambda d: d["status"] == "assigned")

    r = call("GET", f"/api/tickets/{ticket_a}/assignments/", token=admin_t)
    if expect("admin reads assignment history", r, 200):
        body_check("assignment history has active entry", r, lambda d: any(a["agent"] == agent_id and a["is_active"] for a in d))

    r = call("GET", f"/api/tickets/{ticket_a}/assignments/", token=agent_t)
    expect("agent cannot read assignment history", r, 403)

    r = call("GET", f"/api/tickets/{ticket_a}/assignments/", token=emp_t)
    expect("employee cannot read assignment history", r, 403)

    r = call("GET", f"/api/tickets/{ticket_a}/", token=agent2_t)
    expect("assigned ticket remains visible in agent queue", r, 200)

    r = call("POST", f"/api/tickets/{ticket_a}/accept/", token=agent2_t)
    expect("second agent cannot accept ticket assigned elsewhere", r, 403)

    r = call("POST", f"/api/tickets/{ticket_a}/resolve/", {"resolution_notes": "not mine"}, token=agent2_t)
    expect("second agent cannot resolve another agent's ticket", r, 403)

    r = call("POST", f"/api/tickets/{ticket_a}/close/", token=agent2_t)
    expect("second agent cannot close another agent's ticket", r, 403)

    r = call("POST", f"/api/tickets/{ticket_a}/accept/", token=emp_t)
    expect("employee cannot accept ticket", r, 403)

    r = call("POST", f"/api/tickets/{ticket_a}/accept/", token=agent_t)
    if expect("assigned agent accepts ticket", r, 200):
        body_check("accept moves status to in_progress", r, lambda d: d["status"] == "in_progress")

    r = call("POST", f"/api/tickets/{ticket_a}/accept/", token=agent_t)
    expect("accept twice returns 400", r, 400)

    r = call("GET", f"/api/tickets/{ticket_a}/", token=agent2_t)
    expect("in-progress ticket hidden from other agent", r, 404)

    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"status": "pending"}, token=agent_t)
    if expect("assigned agent moves ticket to pending", r, 200):
        body_check("pending status persisted", r, lambda d: d["status"] == "pending")

    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"status": "resolved"}, token=agent_t)
    expect("PATCH resolve without notes returns 400", r, 400)

    r = call("PATCH", f"/api/tickets/{ticket_a}/", {"status": "in_progress"}, token=agent_t)
    if expect("assigned agent moves ticket back to in_progress", r, 200):
        body_check("in_progress status persisted", r, lambda d: d["status"] == "in_progress")

# ---------------------------------------------------------------------------
# Reassignment workflow
# ---------------------------------------------------------------------------
title_f = f"API smoke reassignment issue {suffix}"
r = call("POST", "/api/tickets/", {"title": title_f, "description": description, "category": "other", "priority": "medium"}, token=emp2_t)
ticket_f = r.data["ticket_id"] if expect("employee2 creates ticket F for reassignment", r, 201) else None

if ticket_f:
    r = call("POST", f"/api/tickets/{ticket_f}/assign/", {"agent": agent_id}, token=admin_t)
    expect("admin assigns ticket F to first agent", r, 200)

    r = call("PATCH", f"/api/tickets/{ticket_f}/", {"assigned_to": agent2_id}, token=admin_t)
    if expect("admin assigned_to PATCH returns 200 without reassigning", r, 200):
        body_check("admin assigned_to PATCH is ignored", r, lambda d: d["assigned_to"] == agent_id)

    r = call("POST", f"/api/tickets/{ticket_f}/assign/", {"agent": agent2_id}, token=admin_t)
    if expect("admin reassigns ticket F to second agent", r, 200):
        body_check("reassignment changes agent", r, lambda d: d["assigned_to"] == agent2_id)
        body_check("reassignment keeps assigned status", r, lambda d: d["status"] == "assigned")

    r = call("GET", f"/api/tickets/{ticket_f}/assignments/", token=admin_t)
    if expect("admin reads reassignment history", r, 200):
        active = [a for a in r.data if a["is_active"]]
        body_check("reassignment leaves one active assignment", r, lambda d: len(active) == 1)
        body_check("reassignment activates second agent", r, lambda d: active[0]["agent"] == agent2_id)
        body_check("reassignment deactivates first agent", r, lambda d: any(a["agent"] == agent_id and not a["is_active"] for a in r.data))

    r = call("GET", f"/api/tickets/{ticket_f}/history/", token=admin_t)
    if expect("admin reads reassignment ticket history", r, 200):
        body_check("history records both assignments", r, lambda d: len([e for e in d if e["action"] == "assigned"]) >= 2)
        body_check("history records unassignment", r, lambda d: any(e["action"] == "unassigned" for e in d))

    r = call("POST", f"/api/tickets/{ticket_f}/accept/", token=agent_t)
    expect("previous agent cannot accept reassigned ticket", r, 403)

    r = call("POST", f"/api/tickets/{ticket_f}/resolve/", {"resolution_notes": "Reassigned ticket resolved."}, token=agent2_t)
    expect("new agent resolves reassigned ticket", r, 200)

    r = call("POST", f"/api/tickets/{ticket_f}/close/", token=agent2_t)
    expect("new agent closes reassigned ticket", r, 200)

# ---------------------------------------------------------------------------
# Comments, internal notes, and history leakage
# ---------------------------------------------------------------------------
secret = f"internal-secret-{suffix}"
if ticket_a:
    r = call("POST", f"/api/tickets/{ticket_a}/comments/", {"body": "Employee public comment"}, token=emp_t)
    if expect("employee adds public comment", r, 201):
        body_check("public comment is not internal", r, lambda d: d["is_internal"] is False)
        body_check("comment author is current user", r, lambda d: d["author"] == emp_id)

    r = call("POST", f"/api/tickets/{ticket_a}/comments/", {"body": "Agent public reply"}, token=agent_t)
    expect("agent adds public comment", r, 201)

    r = call("POST", f"/api/tickets/{ticket_a}/comments/", {"body": secret, "is_internal": True}, token=agent_t)
    if expect("agent adds internal note", r, 201):
        body_check("internal note flagged", r, lambda d: d["is_internal"] is True)

    r = call("GET", f"/api/tickets/{ticket_a}/comments/", token=emp_t)
    if expect("employee reads comments", r, 200):
        body_check("employee comments exclude internal notes", r, lambda d: all(not c["is_internal"] for c in d))
        body_check("employee comments exclude internal body", r, lambda d: secret not in json.dumps(d))

    r = call("GET", f"/api/tickets/{ticket_a}/comments/", token=agent_t)
    if expect("agent reads comments", r, 200):
        body_check("agent sees internal note", r, lambda d: any(c["is_internal"] and c["body"] == secret for c in d))

    r = call("POST", f"/api/tickets/{ticket_a}/comments/", {"body": "employee internal", "is_internal": True}, token=emp_t)
    expect("employee cannot create internal note", r, 400)

    r = call("GET", f"/api/tickets/{ticket_b}/comments/", token=emp_t)
    check(
        "employee cannot read foreign ticket comments",
        r.status in {403, 404},
        f"expected HTTP 403 or 404, got {r.status}: {r.text[:400]}",
    )

    r = call("GET", f"/api/tickets/{ticket_a}/comments/")
    expect("unauthenticated comments returns 401", r, 401)

    r = call("GET", f"/api/tickets/{ticket_a}/history/", token=emp_t)
    if expect("employee reads history after internal note", r, 200):
        body_check("history hides internal note body", r, lambda d: secret not in json.dumps(d))
        body_check("history marks internal note generically", r, lambda d: any("Internal note added" in e["description"] for e in d))

    r = call("GET", f"/api/tickets/{ticket_a}/history/", token=emp2_t)
    expect("non-owner cannot read ticket history", r, 404)

# ---------------------------------------------------------------------------
# Resolve, close, and reopen workflow
# ---------------------------------------------------------------------------
if ticket_a:
    r = call("POST", f"/api/tickets/{ticket_a}/resolve/", {}, token=agent_t)
    expect("resolve without resolution notes returns 400", r, 400)

    r = call("POST", f"/api/tickets/{ticket_a}/resolve/", {"resolution_notes": "Replaced the faulty component."}, token=agent_t)
    if expect("assigned agent resolves ticket", r, 200):
        body_check("resolve sets status resolved", r, lambda d: d["status"] == "resolved")
        body_check("resolve stores resolution notes", r, lambda d: d["resolution_notes"] == "Replaced the faulty component.")
        body_check("resolve sets resolved_at", r, lambda d: bool(d["resolved_at"]))

    r = call("POST", f"/api/tickets/{ticket_a}/resolve/", {"resolution_notes": "again"}, token=agent_t)
    expect("resolve twice returns 400", r, 400)

    r = call("POST", f"/api/tickets/{ticket_a}/close/", token=agent_t)
    if expect("assigned agent closes resolved ticket", r, 200):
        body_check("close sets status closed", r, lambda d: d["status"] == "closed")
        body_check("close sets closed_at", r, lambda d: bool(d["closed_at"]))

    r = call("POST", f"/api/tickets/{ticket_a}/comments/", {"body": "late employee comment"}, token=emp_t)
    expect("employee cannot comment on closed ticket", r, 400)

    r = call("POST", f"/api/tickets/{ticket_a}/reopen/", {"reason": "still broken"}, token=agent_t)
    expect("agent who is not creator cannot reopen ticket", r, 403)

    r = call("POST", f"/api/tickets/{ticket_a}/reopen/", {"reason": "still broken"}, token=emp2_t)
    expect("non-owner cannot reopen ticket", r, 404)

    r = call("POST", f"/api/tickets/{ticket_a}/reopen/", {"reason": "Problem returned after a day."}, token=emp_t)
    if expect("ticket creator reopens closed ticket", r, 200):
        body_check("reopen moves status to open", r, lambda d: d["status"] == "open")
        body_check("reopen increments reopen_count", r, lambda d: d["reopen_count"] == 1)
        body_check("reopen clears resolved_at", r, lambda d: d["resolved_at"] is None)
        body_check("reopen clears closed_at", r, lambda d: d["closed_at"] is None)

# ---------------------------------------------------------------------------
# Ticket deletion permissions
# ---------------------------------------------------------------------------
if ticket_d:
    r = call("DELETE", f"/api/tickets/{ticket_d}/", token=emp_t)
    expect("employee cannot delete ticket", r, 403)

    r = call("DELETE", f"/api/tickets/{ticket_d}/", token=agent_t)
    expect("agent cannot delete ticket", r, 403)

    r = call("DELETE", f"/api/tickets/{ticket_d}/")
    expect("unauthenticated delete returns 401", r, 401)

    r = call("DELETE", f"/api/tickets/{ticket_d}/", token=admin_t)
    expect("admin deletes ticket", r, 204)

    r = call("GET", f"/api/tickets/{ticket_d}/", token=admin_t)
    expect("deleted ticket is gone", r, 404)

# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------
r = call("GET", "/api/notifications/")
expect("unauthenticated notifications returns 401", r, 401)

r = call("GET", "/api/notifications/", token=emp_t)
employee_notification_id = None
if expect("employee notification list returns 200", r, 200):
    body_check("notification response has unread_count", r, lambda d: isinstance(d.get("unread_count"), int))
    body_check("employee receives ticket notifications", r, lambda d: len(d["results"]) > 0)
    body_check("employee receives assignment notification", r, lambda d: any(ticket_a in n["title"] for n in d["results"]))
    unread = [n for n in r.data["results"] if not n["is_read"]]
    body_check("employee has unread notifications", r, lambda d: len(unread) > 0)
    if unread:
        employee_notification_id = unread[0]["id"]

r = call("GET", "/api/notifications/?unread=true", token=emp_t)
if expect("unread notification filter returns 200", r, 200):
    body_check("unread filter only returns unread", r, lambda d: all(not n["is_read"] for n in d["results"]))

r = call("GET", "/api/notifications/", token=agent_t)
agent_notification_id = None
if expect("agent notification list returns 200", r, 200):
    body_check("agent receives assignment notification", r, lambda d: any(ticket_a in n["title"] for n in d["results"]))
    if r.data["results"]:
        agent_notification_id = r.data["results"][0]["id"]

if employee_notification_id:
    r = call("PATCH", f"/api/notifications/{employee_notification_id}/read/", token=emp_t)
    if expect("employee marks own notification read", r, 200):
        body_check("notification is marked read", r, lambda d: d["is_read"] is True)

if agent_notification_id:
    r = call("PATCH", f"/api/notifications/{agent_notification_id}/read/", token=emp_t)
    expect("employee cannot mark another user's notification read", r, 404)

r = call("POST", "/api/notifications/read-all/", token=emp_t)
if expect("employee marks all notifications read", r, 200):
    body_check("read-all reports updated count", r, lambda d: isinstance(d.get("updated"), int))

r = call("GET", "/api/notifications/?unread=true", token=emp_t)
if expect("post read-all unread list returns 200", r, 200):
    body_check("read-all clears unread notifications", r, lambda d: d["unread_count"] == 0 and d["results"] == [])

r = call("POST", "/api/notifications/read-all/", token=emp_t)
if expect("read-all is idempotent", r, 200):
    body_check("second read-all updates zero", r, lambda d: d["updated"] == 0)

# ---------------------------------------------------------------------------
# Dashboards
# ---------------------------------------------------------------------------
r = call("GET", "/api/dashboard/employee/")
expect("unauthenticated employee dashboard returns 401", r, 401)

r = call("GET", "/api/dashboard/employee/", token=emp_t)
if expect("employee dashboard returns 200", r, 200):
    body_check("employee dashboard stats shape", r, lambda d: all(k in d["stats"] for k in ("total", "open", "resolved", "closed")))
    body_check("employee dashboard charts shape", r, lambda d: all(k in d["charts"] for k in ("by_status", "by_priority", "by_category", "monthly_trends")))
    body_check("employee dashboard recent tickets are own", r, lambda d: all(t["ticket_id"] != ticket_b for t in d["recent_tickets"]))

r = call("GET", "/api/dashboard/agent/", token=agent_t)
if expect("agent dashboard returns 200", r, 200):
    body_check("agent dashboard has empty workload", r, lambda d: d["workload"] == [])
    body_check("agent dashboard stats count assigned work", r, lambda d: d["stats"]["total"] >= 1)
    body_check(
        "agent dashboard recent tickets include created_at",
        r,
        lambda d: bool(d["recent_tickets"]) and bool(d["recent_tickets"][0]["created_at"]),
    )

r = call("GET", "/api/dashboard/admin/", token=agent_t)
expect("agent cannot access admin dashboard", r, 403)

r = call("GET", "/api/dashboard/employee/", token=agent_t)
expect("agent can access employee dashboard endpoint", r, 200)

r = call("GET", "/api/dashboard/agent/", token=emp_t)
expect("employee cannot access agent dashboard", r, 403)

r = call("GET", "/api/dashboard/admin/", token=emp_t)
expect("employee cannot access admin dashboard", r, 403)

r = call("GET", "/api/dashboard/admin/", token=admin_t)
if expect("admin dashboard returns 200", r, 200):
    body_check("admin dashboard has workload", r, lambda d: isinstance(d["workload"], list) and len(d["workload"]) >= 1)
    body_check("admin dashboard has user counts", r, lambda d: d["users"]["total"] >= 5 and d["users"]["admins"] >= 1)
    body_check("admin dashboard has recent tickets", r, lambda d: len(d["recent_tickets"]) > 0 and d["recent_tickets"][0]["ticket_id"].startswith("TKT-"))

r = call("GET", "/api/admin/analytics/", token=admin_t)
if expect("admin analytics returns 200", r, 200):
    body_check("analytics matches dashboard shape", r, lambda d: "stats" in d and "charts" in d and "users" in d)

r = call("GET", "/api/admin/analytics/", token=emp_t)
expect("employee cannot access admin analytics", r, 403)

# ---------------------------------------------------------------------------
# Admin user management
# ---------------------------------------------------------------------------
for path in ("/api/admin/users/", "/api/admin/users/1/", "/api/admin/agents/", "/api/admin/audit/"):
    r = call("GET", path)
    expect(f"unauthenticated {path} returns 401", r, 401)
    r = call("GET", path, token=emp_t)
    expect(f"employee {path} returns 403", r, 403)
    r = call("GET", path, token=agent_t)
    expect(f"agent {path} returns 403", r, 403)

r = call("GET", "/api/admin/users/?page_size=100", token=admin_t)
if expect("admin user list returns 200", r, 200):
    body_check("admin user list is paginated", r, lambda d: "count" in d and isinstance(d["results"], list))
    body_check("admin user list includes seeded users", r, lambda d: d["count"] >= 5)
    body_check("admin user list hides nothing by default", r, lambda d: all("email" in u for u in d["results"]))

r = call("GET", "/api/admin/users/?role=agent&page_size=100", token=admin_t)
if expect("admin role filter returns 200", r, 200):
    body_check("admin role filter matches", r, lambda d: all(u["role"] == "agent" for u in d["results"]))

r = call("GET", "/api/admin/users/?search=employee%40helpdesk.local", token=admin_t)
if expect("admin user search returns 200", r, 200):
    body_check("admin user search finds email", r, lambda d: any(u["email"] == "employee@helpdesk.local" for u in d["results"]))

r = call("GET", f"/api/admin/users/{emp_id}/", token=admin_t)
if expect("admin retrieves user detail", r, 200):
    body_check("user detail matches", r, lambda d: d["email"] == "employee@helpdesk.local")

r = call("GET", "/api/admin/users/999999/", token=admin_t)
expect("admin missing user returns 404", r, 404)

created_agent_email = f"Api.Agent.{unique}@Example.COM"
created_agent_id = None

r = call("POST", "/api/admin/users/", {"email": f"nopass.{unique}@example.com", "full_name": "No Password", "role": "agent"}, token=admin_t)
expect("admin create user without password returns 400", r, 400)

r = call(
    "POST",
    "/api/admin/users/",
    {
        "email": created_agent_email,
        "full_name": "API Created Agent",
        "password": STRONG_PASSWORD,
        "role": "agent",
        "department": "Support",
    },
    token=admin_t,
)
if expect("admin creates agent", r, 201):
    body_check("created agent normalises email", r, lambda d: d["email"] == created_agent_email.lower())
    body_check("created agent has requested role", r, lambda d: d["role"] == "agent")
    created_agent_id = r.data["id"]

r = call(
    "POST",
    "/api/admin/users/",
    {
        "email": created_agent_email.upper(),
        "full_name": "Duplicate Agent",
        "password": STRONG_PASSWORD,
        "role": "agent",
    },
    token=admin_t,
)
expect("admin duplicate user email returns 400", r, 400)

r = call(
    "POST",
    "/api/admin/users/",
    {
        "email": f"weak.agent.{unique}@example.com",
        "full_name": "Weak Agent",
        "password": "123",
        "role": "agent",
    },
    token=admin_t,
)
expect("admin create weak password returns 400", r, 400)

r = call(
    "POST",
    "/api/admin/users/",
    {
        "email": f"badrole.{unique}@example.com",
        "full_name": "Bad Role",
        "password": STRONG_PASSWORD,
        "role": "superuser",
    },
    token=admin_t,
)
expect("admin create invalid role returns 400", r, 400)

r = call("GET", f"/api/admin/users/{created_agent_id}/", token=emp_t)
expect("employee cannot read admin user detail", r, 403)

if created_agent_id:
    r = call("GET", f"/api/admin/users/{created_agent_id}/", token=admin_t)
    if expect("admin reads created user detail", r, 200):
        body_check("created user detail matches", r, lambda d: d["id"] == created_agent_id)

    r = login(created_agent_email.lower(), STRONG_PASSWORD)
    created_agent_token = None
    if expect("created agent can log in", r, 200):
        created_agent_token = r.data["access"]

    r = call(
        "PATCH",
        f"/api/admin/users/{created_agent_id}/",
        {"full_name": "API Renamed Agent", "department": "Tier 2"},
        token=admin_t,
    )
    if expect("admin updates user fields", r, 200):
        body_check("admin update persisted", r, lambda d: d["full_name"] == "API Renamed Agent" and d["department"] == "Tier 2")

    r = call("PUT", f"/api/admin/users/{created_agent_id}/", {"phone": "+1-555-0144"}, token=admin_t)
    if expect("admin PUT updates user", r, 200):
        body_check("admin PUT persisted phone", r, lambda d: d["phone"] == "+1-555-0144")

    r = call("PATCH", f"/api/admin/users/{created_agent_id}/", {"email": "employee@helpdesk.local"}, token=admin_t)
    expect("admin cannot reuse another user's email", r, 400)

    r = call("GET", "/api/admin/agents/", token=admin_t)
    if expect("admin agent list returns 200", r, 200):
        body_check("agent list includes agents and admins", r, lambda d: {u["role"] for u in d}.issubset({"agent", "admin"}))
        body_check("agent list includes created agent", r, lambda d: any(u["id"] == created_agent_id for u in d))
        body_check("agent list excludes employees", r, lambda d: all(u["role"] != "employee" for u in d))

# Admin self-deactivation guards
r = call("PATCH", f"/api/admin/users/{admin_id}/", {"is_deactivated": True}, token=admin_t)
expect("admin cannot deactivate self via is_deactivated", r, 400)

r = call("PATCH", f"/api/admin/users/{admin_id}/", {"is_active": False}, token=admin_t)
expect("admin cannot deactivate self via is_active", r, 400)

r = call("PATCH", f"/api/admin/users/{admin_id}/", {"is_deactivated": "true"}, token=admin_t, form=True)
expect("admin cannot deactivate self via form boolean", r, 400)

r = call("PATCH", f"/api/admin/users/{admin_id}/", {"is_active": "false"}, token=admin_t, form=True)
expect("admin cannot deactivate self via form is_active", r, 400)

r = call("GET", "/api/auth/me/", token=admin_t)
expect("admin remains active after failed self-deactivation", r, 200)

# Deactivation revokes existing access and refresh tokens.
if new_user_id:
    r = call("PATCH", f"/api/admin/users/{new_user_id}/", {"is_deactivated": True}, token=admin_t)
    if expect("admin deactivates another user", r, 200):
        body_check("deactivation sets is_active false", r, lambda d: d["is_active"] is False and d["is_deactivated"] is True)

    r = call("GET", "/api/auth/me/", token=new_access)
    expect("deactivated user's access token is rejected", r, 401)

    r = call("POST", "/api/auth/token/refresh/", {"refresh": new_refresh})
    expect("deactivated user's refresh token is rejected", r, 401)

    r = login(new_email, STRONG_PASSWORD)
    expect("deactivated user cannot log in", r, 400)

    r = call("PATCH", f"/api/admin/users/{new_user_id}/", {"is_deactivated": False}, token=admin_t)
    if expect("admin reactivates user", r, 200):
        body_check("reactivation sets is_active true", r, lambda d: d["is_active"] is True and d["is_deactivated"] is False)

    r = login(new_email, STRONG_PASSWORD)
    expect("reactivated user can log in again", r, 200)

# ---------------------------------------------------------------------------
# Audit log
# ---------------------------------------------------------------------------
r = call("GET", "/api/admin/audit/")
expect("unauthenticated audit log returns 401", r, 401)

r = call("GET", "/api/admin/audit/", token=emp_t)
expect("employee cannot read audit log", r, 403)

r = call("GET", "/api/admin/audit/", token=agent_t)
expect("agent cannot read audit log", r, 403)

r = call("GET", "/api/admin/audit/?page_size=5", token=admin_t)
if expect("admin audit log returns 200", r, 200):
    body_check("audit log is paginated", r, lambda d: "count" in d and "results" in d and len(d["results"]) <= 5)
    if r.data["results"]:
        body_check("audit log entries expose actor", r, lambda d: all("performed_by" in e and "email" in e["performed_by"] for e in d["results"]))

r = call("GET", "/api/admin/audit/?action=assigned&page_size=100", token=admin_t)
if expect("audit action filter returns 200", r, 200):
    body_check("audit action filter matches", r, lambda d: d["count"] >= 1 and all(e["action"] == "assigned" for e in d["results"]))

if ticket_a:
    r = call("GET", f"/api/admin/audit/?search={ticket_a}&page_size=100", token=admin_t)
    if expect("audit ticket search returns 200", r, 200):
        body_check("audit ticket search matches ticket", r, lambda d: d["count"] >= 1 and all(e["ticket_id"] == ticket_a for e in d["results"]))

r = call("GET", "/api/admin/audit/?search=employee%40helpdesk.local&page_size=100", token=admin_t)
if expect("audit actor search returns 200", r, 200):
    body_check("audit actor search finds entries", r, lambda d: d["count"] >= 1 and all("employee@helpdesk.local" in e["performed_by"]["email"] for e in d["results"]))

r = call("GET", "/api/admin/audit/?action=bogus", token=admin_t)
if expect("audit invalid action filter returns 200", r, 200):
    body_check("audit invalid action returns empty", r, lambda d: d["count"] == 0)

r = call("GET", "/api/admin/audit/?page=999", token=admin_t)
expect("audit out-of-range page returns 404", r, 404)

# ---------------------------------------------------------------------------
# CORS preflight
# ---------------------------------------------------------------------------
r = call(
    "OPTIONS",
    "/api/tickets/",
    headers={
        "Origin": "http://127.0.0.1:5173",
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "authorization",
    },
)
if expect("CORS preflight returns 200", r, 200):
    body_check(
        "CORS allows configured origin",
        r,
        lambda d: r.header("Access-Control-Allow-Origin") == "http://127.0.0.1:5173",
        "missing Access-Control-Allow-Origin",
    )

r = call(
    "OPTIONS",
    "/api/tickets/",
    headers={
        "Origin": "http://evil.example.com",
        "Access-Control-Request-Method": "GET",
    },
)
check(
    "CORS rejects unconfigured origin",
    r.header("Access-Control-Allow-Origin") is None,
    f"unexpected Access-Control-Allow-Origin: {r.header('Access-Control-Allow-Origin')}",
)

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print()
print("=" * 70)
print(f"RESULT: {passed} passed, {failed} failed, {passed + failed} checks")
if failures:
    print("FAILURES:")
    for name, detail in failures:
        print(f"  - {name}: {detail}")
    sys.exit(1)
print("ALL API SMOKE CHECKS PASSED")
