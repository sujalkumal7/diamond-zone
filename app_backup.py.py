
from flask import Flask, request, redirect, url_for, render_template_string
import sqlite3
import re
import secrets
from pathlib import Path
from datetime import datetime

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "orders.db"

# These are SAMPLE prices for development.
# Update them before offering any real service.
PACKAGES = [
    {"name": "100 Diamonds", "price": 150, "tag": "STARTER"},
    {"name": "310 Diamonds", "price": 450, "tag": "POPULAR"},
    {"name": "520 Diamonds", "price": 750, "tag": "VALUE PACK"},
    {"name": "1060 Diamonds", "price": 1450, "tag": "MEGA PACK"},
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

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Diamond Zone | Free Fire Top-Up</title>
<style>
:root {
    --bg: #080d19;
    --panel: #111a2d;
    --line: #243552;
    --blue: #4bd8ff;
    --purple: #9475ff;
    --text: #f5f7ff;
    --muted: #aab7ce;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: var(--bg);
    color: var(--text);
}
header {
    position: sticky;
    top: 0;
    z-index: 5;
    background: rgba(8,13,25,.96);
    border-bottom: 1px solid var(--line);
    padding: 17px 6%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
}
.logo { font-size: 21px; font-weight: 900; }
.logo span { color: var(--blue); }
nav a {
    color: var(--muted);
    text-decoration: none;
    margin-left: 18px;
    font-size: 14px;
}
nav a:hover { color: var(--blue); }
.hero {
    padding: 75px 20px 55px;
    text-align: center;
    background:
        radial-gradient(ellipse at top, #192b50 0%, #080d19 65%);
}
.pill {
    display: inline-block;
    border: 1px solid #34547b;
    border-radius: 30px;
    padding: 8px 15px;
    color: var(--blue);
    font-size: 12px;
    letter-spacing: 1px;
}
h1 {
    font-size: clamp(37px, 7vw, 65px);
    line-height: 1.08;
    margin: 22px 0 15px;
}
h1 span {
    color: var(--blue);
    text-shadow: 0 0 32px #2375ae55;
}
.hero p {
    max-width: 570px;
    margin: 0 auto;
    line-height: 1.7;
    color: var(--muted);
}
.btn {
    display: inline-block;
    border: 0;
    border-radius: 9px;
    background: linear-gradient(110deg, var(--blue), #7aa5ff);
    color: #07101e;
    font-weight: 800;
    padding: 14px 20px;
    margin-top: 25px;
    text-decoration: none;
    cursor: pointer;
}
section { padding: 45px 6%; }
.section-heading { text-align: center; margin-bottom: 28px; }
.section-heading h2 { font-size: 30px; margin-bottom: 10px; }
.section-heading p { color: var(--muted); }
.packages {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(205px, 1fr));
    gap: 18px;
    max-width: 1050px;
    margin: auto;
}
.card {
    padding: 23px;
    border: 1px solid var(--line);
    border-radius: 16px;
    background: linear-gradient(145deg, #15213a, #0e1525);
    transition: transform .2s, border-color .2s;
}
.card:hover {
    transform: translateY(-5px);
    border-color: var(--blue);
}
.tag {
    font-size: 10px;
    font-weight: bold;
    letter-spacing: 1px;
    color: var(--blue);
}
.diamond { font-size: 40px; margin: 18px 0 10px; }
.card h3 { margin: 8px 0; font-size: 20px; }
.price { font-size: 25px; font-weight: 900; }
.small { color: var(--muted); font-size: 12px; }
.card button { width: 100%; margin-top: 15px; }
.order-wrap { max-width: 650px; margin: auto; }
form, .notice, .success {
    padding: 25px;
    border: 1px solid var(--line);
    border-radius: 16px;
    background: var(--panel);
}
label { display: block; margin: 17px 0 8px; font-size: 14px; }
input, select {
    width: 100%;
    background: #091120;
    border: 1px solid #2b3c5b;
    color: white;
    border-radius: 8px;
    padding: 13px;
    font-size: 15px;
}
input:focus, select:focus { outline: 1px solid var(--blue); }
form .btn { width: 100%; }
.notice {
    margin-top: 18px;
    color: var(--muted);
    line-height: 1.7;
    font-size: 13px;
}
.success {
    margin: 0 auto 20px;
    border-color: #287d69;
    line-height: 1.7;
    overflow-wrap: anywhere;
}
.error { color: #ff8b9a; margin-top: 15px; }
footer {
    border-top: 1px solid var(--line);
    text-align: center;
    padding: 28px 15px;
    color: var(--muted);
    font-size: 13px;
    line-height: 1.7;
}
@media (max-width: 560px) {
    header { padding: 15px 4%; }
    nav a { margin-left: 8px; font-size: 12px; }
    .logo { font-size: 17px; }
    section { padding: 35px 5%; }
    .hero { padding-top: 55px; }
}
</style>
</head>
<body>

<header>
    <div class="logo">💎 DIAMOND <span>ZONE</span></div>
    <nav>
        <a href="#packages">Packages</a>
        <a href="#order">Order</a>
    </nav>
</header>

<main>
    <div class="hero">
        <span class="pill">YOUR GAMING ZONE</span>
        <h1>LEVEL UP YOUR<br><span>FREE FIRE</span></h1>
        <p>
            Choose a diamond package and submit your player details
            through our simple demo order form.
        </p>
        <a class="btn" href="#packages">EXPLORE PACKAGES ↓</a>
    </div>

    <section id="packages">
        <div class="section-heading">
            <h2>Diamond Packages</h2>
            <p>Choose the package that works for you.</p>
        </div>

        <div class="packages">
        {% for p in packages %}
            <div class="card">
                <div class="tag">{{ p.tag }}</div>
                <div class="diamond">💎</div>
                <h3>{{ p.name }}</h3>
                <div class="price">Rs. {{ "{:,}".format(p.price) }}</div>
                <div class="small">Sample development price</div>
                <button class="btn" type="button"
                    onclick="choosePackage('{{ p.name }}')">
                    SELECT PACKAGE
                </button>
            </div>
        {% endfor %}
        </div>
    </section>

    <section id="order">
        <div class="section-heading">
            <h2>Place a Demo Order</h2>
            <p>Enter your details carefully.</p>
        </div>

        <div class="order-wrap">
            {% if order_id %}
            <div class="success">
                <h3>✅ Demo order saved!</h3>
                Your reference is <strong>{{ order_id }}</strong>.<br>
                Status: Demo order received.<br>
                This is a local demonstration, not a confirmed purchase.
            </div>
            {% endif %}

            <form method="POST" action="/">
                <label for="player_name">Your name</label>
                <input id="player_name" name="player_name"
                    maxlength="80" required
                    placeholder="Enter your name">

                <label for="player_uid">Free Fire Player UID</label>
                <input id="player_uid" name="player_uid"
                    inputmode="numeric" pattern="[0-9]{5,20}"
                    maxlength="20" required
                    placeholder="Enter your numeric Player UID">

                <label for="contact">Contact email or phone</label>
                <input id="contact" name="contact"
                    maxlength="100" required
                    placeholder="For example, your email or phone">

                <label for="package">Select diamond package</label>
                <select id="package" name="package" required>
                    <option value="">-- Choose a package --</option>
                    {% for p in packages %}
                    <option value="{{ p.name }}"
                        {% if selected_package == p.name %}selected{% endif %}>
                        {{ p.name }} — Rs. {{ "{:,}".format(p.price) }}
                    </option>
                    {% endfor %}
                </select>

                <button class="btn" type="submit">SUBMIT DEMO ORDER</button>

                {% if error %}
                <p class="error">{{ error }}</p>
                {% endif %}
            </form>

            <div class="notice">
                <strong>Demo only:</strong> Prices are examples. No payment
                is collected, no diamonds are delivered, and no payment is
                verified by this website yet. Do not send wallet PINs,
                passwords, or OTPs to anyone.
            </div>
        </div>
    </section>
</main>

<footer>
    💎 Diamond Zone · Gaming Top-Up Demo<br>
    Not an official Garena or Free Fire website.
</footer>

<script>
function choosePackage(name) {
    document.getElementById("package").value = name;
    document.getElementById("order").scrollIntoView({behavior: "smooth"});
}
</script>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        player_name = request.form.get("player_name", "").strip()
        player_uid = request.form.get("player_uid", "").strip()
        contact = request.form.get("contact", "").strip()
        package_name = request.form.get("package", "").strip()

        chosen = next(
            (p for p in PACKAGES if p["name"] == package_name),
            None
        )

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
            return render_template_string(
                HTML, packages=PACKAGES, error=error,
                order_id=None, selected_package=package_name
            ), 400

        order_id = "DZ-" + secrets.token_hex(4).upper()

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                INSERT INTO orders
                (order_id, player_uid, player_name, contact,
                 package, price, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                order_id, player_uid, player_name, contact,
                chosen["name"], chosen["price"],
                "Demo order received",
                datetime.now().isoformat(timespec="seconds")
            ))

        return redirect(url_for("home", order=order_id))

    return render_template_string(
        HTML,
        packages=PACKAGES,
        error=None,
        order_id=request.args.get("order"),
        selected_package=""
    )

if __name__ == "__main__":
    init_db()
    print("Diamond Zone is starting...")
    print("Open http://127.0.0.1:5000 in your browser")
    app.run(debug=True)
