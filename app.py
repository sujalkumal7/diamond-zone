from flask import Flask, request, redirect, url_for, render_template_string, session
import sqlite3
import re
import secrets
import hmac
import os
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
# For local development. Set FLASK_SECRET_KEY before public deployment.
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
# Temporary local-only password. Set DIAMOND_ADMIN_PASSWORD to your own password
# before any deployment, and never expose the Flask development server publicly.
ADMIN_PASSWORD = os.environ.get("DIAMOND_ADMIN_PASSWORD", "local-demo-change-me")

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "orders.db"

# SAMPLE development prices only. Confirm legal supplier and real prices before selling.
PACKAGES = [
    {"name": "100 Diamonds", "price": 150, "tag": "STARTER"},
    {"name": "310 Diamonds", "price": 450, "tag": "POPULAR"},
    {"name": "520 Diamonds", "price": 750, "tag": "VALUE PACK"},
    {"name": "1060 Diamonds", "price": 1450, "tag": "MEGA PACK"},
]

ORDER_STATUSES = [
    "Demo order received",
    "Pending payment",
    "Processing",
    "Completed",
    "Cancelled",
]


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE NOT NULL,
                player_uid TEXT NOT NULL,
                player_name TEXT NOT NULL,
                contact TEXT NOT NULL,
                package TEXT NOT NULL,
                price INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'Demo order received',
                created_at TEXT NOT NULL
            )
        """)


HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Diamond Zone | Free Fire Top-Up</title>
<style>
:root{--bg:#080d19;--panel:#111a2d;--line:#243552;--blue:#4bd8ff;--text:#f5f7ff;--muted:#aab7ce}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:Arial,sans-serif;background:var(--bg);color:var(--text)}
header{position:sticky;top:0;z-index:5;background:rgba(8,13,25,.96);border-bottom:1px solid var(--line);padding:17px 6%;display:flex;justify-content:space-between;align-items:center;gap:15px}
.logo{font-size:21px;font-weight:900}.logo span{color:var(--blue)}nav a{color:var(--muted);text-decoration:none;margin-left:18px;font-size:14px}nav a:hover{color:var(--blue)}
.hero{padding:75px 20px 55px;text-align:center;background:radial-gradient(ellipse at top,#192b50 0%,#080d19 65%)}
.pill{display:inline-block;border:1px solid #34547b;border-radius:30px;padding:8px 15px;color:var(--blue);font-size:12px;letter-spacing:1px}
h1{font-size:clamp(37px,7vw,65px);line-height:1.08;margin:22px 0 15px}h1 span{color:var(--blue);text-shadow:0 0 32px #2375ae55}
.hero p{max-width:570px;margin:0 auto;line-height:1.7;color:var(--muted)}section{padding:45px 6%}.section-heading{text-align:center;margin-bottom:28px}.section-heading h2{font-size:30px;margin-bottom:10px}.section-heading p{color:var(--muted)}
.packages{display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:18px;max-width:1050px;margin:auto}.card{padding:23px;border:1px solid var(--line);border-radius:16px;background:linear-gradient(145deg,#15213a,#0e1525);transition:transform .2s,border-color .2s}.card:hover{transform:translateY(-5px);border-color:var(--blue)}
.tag{font-size:10px;font-weight:bold;letter-spacing:1px;color:var(--blue)}.diamond{font-size:40px;margin:18px 0 10px}.card h3{margin:8px 0;font-size:20px}.price{font-size:25px;font-weight:900}.small{color:var(--muted);font-size:12px}
.btn{display:inline-block;border:0;border-radius:9px;background:linear-gradient(110deg,var(--blue),#7aa5ff);color:#07101e;font-weight:800;padding:14px 20px;margin-top:25px;text-decoration:none;cursor:pointer}.card button{width:100%;margin-top:15px}
.order-wrap{max-width:650px;margin:auto}form,.notice,.success{padding:25px;border:1px solid var(--line);border-radius:16px;background:var(--panel)}label{display:block;margin:17px 0 8px;font-size:14px}
input,select{width:100%;background:#091120;border:1px solid #2b3c5b;color:white;border-radius:8px;padding:13px;font-size:15px}input:focus,select:focus{outline:1px solid var(--blue)}form .btn{width:100%}.notice{margin-top:18px;color:var(--muted);line-height:1.7;font-size:13px}.success{margin:0 auto 20px;border-color:#287d69;line-height:1.7;overflow-wrap:anywhere}.error{color:#ff8b9a;margin-top:15px}
footer{border-top:1px solid var(--line);text-align:center;padding:28px 15px;color:var(--muted);font-size:13px;line-height:1.7}@media(max-width:560px){header{padding:15px 4%}nav a{margin-left:8px;font-size:12px}.logo{font-size:17px}section{padding:35px 5%}.hero{padding-top:55px}}
</style>
</head><body>
<header><div class="logo">💎 DIAMOND <span>ZONE</span></div><nav><a href="#packages">Packages</a><a href="#order">Order</a><a href="{{ url_for('admin') }}">Admin</a></nav></header>
<main><div class="hero"><span class="pill">YOUR GAMING ZONE</span><h1>LEVEL UP YOUR<br><span>FREE FIRE</span></h1><p>Choose a diamond package and submit your player details through our simple demo order form.</p><a class="btn" href="#packages">EXPLORE PACKAGES ↓</a></div>
<section id="packages"><div class="section-heading"><h2>Diamond Packages</h2><p>Choose the package that works for you.</p></div><div class="packages">
{% for p in packages %}<div class="card"><div class="tag">{{ p.tag }}</div><div class="diamond">💎</div><h3>{{ p.name }}</h3><div class="price">Rs. {{ "{:,}".format(p.price) }}</div><div class="small">Sample development price</div><button class="btn" type="button" onclick="choosePackage('{{ p.name }}')">SELECT PACKAGE</button></div>{% endfor %}
</div></section>
<section id="order"><div class="section-heading"><h2>Place a Demo Order</h2><p>Enter your details carefully.</p></div><div class="order-wrap">
{% if order_id %}<div class="success"><h3>✅ Demo order saved!</h3>Your reference is <strong>{{ order_id }}</strong>.<br>Status: Demo order received.<br>This is a local demonstration, not a confirmed purchase.</div>{% endif %}
<form method="POST" action="/"><label for="player_name">Your name</label><input id="player_name" name="player_name" maxlength="80" required placeholder="Enter your name">
<label for="player_uid">Free Fire Player UID</label><input id="player_uid" name="player_uid" inputmode="numeric" pattern="[0-9]{5,20}" maxlength="20" required placeholder="Enter your numeric Player UID">
<label for="contact">Contact email or phone</label><input id="contact" name="contact" maxlength="100" required placeholder="For example, your email or phone">
<label for="package">Select diamond package</label><select id="package" name="package" required><option value="">-- Choose a package --</option>{% for p in packages %}<option value="{{ p.name }}" {% if selected_package == p.name %}selected{% endif %}>{{ p.name }} — Rs. {{ "{:,}".format(p.price) }}</option>{% endfor %}</select>
<button class="btn" type="submit">SUBMIT DEMO ORDER</button>{% if error %}<p class="error">{{ error }}</p>{% endif %}</form>
<div class="notice"><strong>Demo only:</strong> Prices are examples. No payment is collected, no diamonds are delivered, and no payment is verified by this website yet. Never share wallet PINs, passwords, or OTPs.</div></div></section></main>
<footer>💎 Diamond Zone · Gaming Top-Up Demo<br>Not an official Garena or Free Fire website.</footer>
<script>function choosePackage(name){document.getElementById('package').value=name;document.getElementById('order').scrollIntoView({behavior:'smooth'});}</script></body></html>
"""

ADMIN_HTML = r"""
<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Diamond Zone Admin</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#080d19;color:#f5f7ff;font-family:Arial,sans-serif}header{padding:20px 5%;border-bottom:1px solid #243552;display:flex;justify-content:space-between;gap:15px;flex-wrap:wrap}a{color:#4bd8ff}.wrap{max-width:1150px;margin:35px auto;padding:0 16px}h1{font-size:30px}.muted{color:#aab7ce;line-height:1.6}.panel{background:#111a2d;border:1px solid #243552;border-radius:14px;padding:22px;margin-bottom:20px}label{display:block;margin:14px 0 7px}input,select{width:100%;max-width:420px;background:#091120;color:white;border:1px solid #304363;padding:11px;border-radius:7px}button{background:#4bd8ff;border:0;border-radius:7px;padding:11px 15px;font-weight:bold;cursor:pointer;margin-top:10px}table{width:100%;border-collapse:collapse;min-width:870px}th,td{text-align:left;padding:12px;border-bottom:1px solid #283953;vertical-align:top;font-size:13px}th{color:#4bd8ff}.table-wrap{overflow-x:auto}.status-form{display:flex;gap:8px;align-items:center;min-width:225px}.status-form select{max-width:160px}.status-form button{margin-top:0}.warning{border:1px solid #88652b;background:#241d12;padding:12px;border-radius:8px;color:#ffe0a1;line-height:1.5}.error{color:#ff9aaa}.small{font-size:12px;color:#aab7ce}.logout{background:transparent;color:#4bd8ff;border:1px solid #4bd8ff;margin:0}
</style></head><body><header><strong>💎 DIAMOND ZONE — ADMIN</strong><a href="{{ url_for('home') }}">← Back to store</a></header><div class="wrap">
{% if not logged_in %}<h1>Admin login</h1><p class="muted">Sign in to view local demo orders.</p><div class="panel"><form method="post" action="{{ url_for('admin') }}"><input type="hidden" name="action" value="login"><label for="password">Admin password</label><input type="password" id="password" name="password" required autofocus><br><button type="submit">Sign in</button>{% if error %}<p class="error">{{ error }}</p>{% endif %}</form><p class="small">First-run local demo password: <code>local-demo-change-me</code>. Change it before any public deployment.</p></div>
{% else %}<h1>Orders dashboard</h1><div class="warning"><strong>Local demo dashboard only.</strong> These are unverified demo orders. Do not mark orders as paid or deliver items based on a screenshot or customer statement. Real payment verification is not configured.</div>
<div class="panel"><p class="muted">Orders saved on this computer: <strong>{{ orders|length }}</strong></p>{% if orders %}<div class="table-wrap"><table><thead><tr><th>Order</th><th>Created</th><th>Customer</th><th>Player UID</th><th>Package</th><th>Price</th><th>Status</th></tr></thead><tbody>
{% for order in orders %}<tr><td><strong>{{ order['order_id'] }}</strong></td><td>{{ order['created_at'] }}</td><td>{{ order['player_name'] }}<br>{{ order['contact'] }}</td><td>{{ order['player_uid'] }}</td><td>{{ order['package'] }}</td><td>Rs. {{ "{:,}".format(order['price']) }}</td><td><form class="status-form" method="post" action="{{ url_for('admin') }}"><input type="hidden" name="action" value="update"><input type="hidden" name="csrf_token" value="{{ csrf_token }}"><input type="hidden" name="order_id" value="{{ order['order_id'] }}"><select name="status" aria-label="Order status">{% for status in statuses %}<option value="{{ status }}" {% if order['status'] == status %}selected{% endif %}>{{ status }}</option>{% endfor %}</select><button type="submit">Save</button></form><div class="small">Current: {{ order['status'] }}</div></td></tr>{% endfor %}
</tbody></table></div>{% else %}<p>No orders yet. Submit a test order on the store homepage to see it here.</p>{% endif %}</div>
<form method="post" action="{{ url_for('admin_logout') }}"><input type="hidden" name="csrf_token" value="{{ csrf_token }}"><button class="logout" type="submit">Log out</button></form>{% endif %}</div></body></html>
"""


@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        player_name = request.form.get("player_name", "").strip()
        player_uid = request.form.get("player_uid", "").strip()
        contact = request.form.get("contact", "").strip()
        package_name = request.form.get("package", "").strip()
        chosen = next((p for p in PACKAGES if p["name"] == package_name), None)
        error = None
        if not player_name or len(player_name) > 80:
            error = "Please enter a valid name."
        elif not re.fullmatch(r"[0-9]{5,20}", player_uid):
            error = "Please enter a numeric Player UID (5–20 digits)."
        elif not contact or len(contact) > 100:
            error = "Please enter a valid contact."
        elif not chosen:
            error = "Please select a valid package."
        if error:
            return render_template_string(HTML, packages=PACKAGES, error=error,
                                          order_id=None, selected_package=package_name), 400
        order_id = "DZ-" + secrets.token_hex(4).upper()
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""INSERT INTO orders
                (order_id, player_uid, player_name, contact, package, price, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (order_id, player_uid, player_name, contact, chosen["name"], chosen["price"],
                 "Demo order received", datetime.now().isoformat(timespec="seconds")))
        return redirect(url_for("home", order=order_id))
    return render_template_string(HTML, packages=PACKAGES, error=None,
                                  order_id=request.args.get("order"), selected_package="")


@app.route("/admin", methods=["GET", "POST"])
def admin():
    error = None
    if request.method == "POST":
        action = request.form.get("action", "")
        if action == "login":
            submitted = request.form.get("password", "")
            if hmac.compare_digest(submitted, ADMIN_PASSWORD):
                session.clear()
                session["admin_logged_in"] = True
                session["csrf_token"] = secrets.token_urlsafe(24)
                return redirect(url_for("admin"))
            error = "Incorrect password. Please try again."
        elif action == "update":
            if not session.get("admin_logged_in"):
                return redirect(url_for("admin"))
            provided_token = request.form.get("csrf_token", "")
            expected_token = session.get("csrf_token", "")
            if not expected_token or not hmac.compare_digest(provided_token, expected_token):
                return "Invalid form token. Refresh the dashboard and try again.", 400
            order_id = request.form.get("order_id", "")
            status = request.form.get("status", "")
            if status not in ORDER_STATUSES:
                return "Invalid status.", 400
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute("UPDATE orders SET status = ? WHERE order_id = ?", (status, order_id))
            return redirect(url_for("admin"))
    if not session.get("admin_logged_in"):
        return render_template_string(ADMIN_HTML, logged_in=False, error=error,
                                      orders=[], statuses=ORDER_STATUSES, csrf_token="")
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    return render_template_string(ADMIN_HTML, logged_in=True, error=None, orders=orders,
                                  statuses=ORDER_STATUSES, csrf_token=session.get("csrf_token", ""))


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin"))
    provided_token = request.form.get("csrf_token", "")
    expected_token = session.get("csrf_token", "")
    if not expected_token or not hmac.compare_digest(provided_token, expected_token):
        return "Invalid form token. Refresh the dashboard and try again.", 400
    session.clear()
    return redirect(url_for("admin"))


if __name__ == "__main__":
    init_db()
    print("Diamond Zone is starting...")
    print("Store: http://127.0.0.1:5000")
    print("Admin: http://127.0.0.1:5000/admin")
    print("Local demo admin password: local-demo-change-me")
    app.run(debug=True, host="127.0.0.1", port=5000)
