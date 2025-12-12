import os
import sqlite3
import calendar as py_calendar
from datetime import datetime, date
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, g, flash
)
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "carbon.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = "change_this_secret_key_in_real_project"

# ------------------------------------------------
# DB helpers
# ------------------------------------------------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()
def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS emission_factors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            subcategory TEXT NOT NULL UNIQUE,
            unit TEXT NOT NULL,
            factor_value REAL NOT NULL,
            last_updated TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS calculations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            total_emission_kg REAL NOT NULL,
            period_type TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS calculation_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            calculation_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            subcategory TEXT NOT NULL,
            input_value REAL NOT NULL,
            unit TEXT NOT NULL,
            emission_kg REAL NOT NULL,
            FOREIGN KEY (calculation_id) REFERENCES calculations(id)
        );

        -- NEW: water usage logs
        CREATE TABLE IF NOT EXISTS water_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            total_l REAL NOT NULL,
            saved_l REAL NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        -- NEW: pollution logs
        CREATE TABLE IF NOT EXISTS pollution_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            vehicle_type TEXT NOT NULL,
            distance_km REAL NOT NULL,
            co2_kg REAL NOT NULL,
            nox_g REAL NOT NULL,
            pm25_g REAL NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """
    )
    db.commit()
    seed_default_factors(db)


def seed_default_factors(db):
    cur = db.execute("SELECT COUNT(*) as cnt FROM emission_factors")
    if cur.fetchone()["cnt"] > 0:
        return

    now = datetime.utcnow().isoformat()
    defaults = [
        ("car_petrol",      "transport",   "kg_co2_per_km",       0.192),
        ("bike_petrol",     "transport",   "kg_co2_per_km",       0.075),
        ("bus",             "transport",   "kg_co2_per_km",       0.105),
        ("metro",           "transport",   "kg_co2_per_km",       0.041),
        ("flight_short",    "transport",   "kg_co2_per_km",       0.15),
        ("electricity_grid","home_energy", "kg_co2_per_kwh",      0.82),
        ("lpg_cylinder",    "home_energy", "kg_co2_per_cylinder", 42.5),
        ("diet_veg",        "food",        "kg_co2_per_month",    100.0),
        ("diet_nonveg",     "food",        "kg_co2_per_month",    200.0),
    ]

    for sub, cat, unit, val in defaults:
        db.execute(
            """
            INSERT OR IGNORE INTO emission_factors
            (category, subcategory, unit, factor_value, last_updated)
            VALUES (?, ?, ?, ?, ?)
            """,
            (cat, sub, unit, val, now),
        )
    db.commit()


def get_emission_factor(subcategory):
    db = get_db()
    row = db.execute(
        "SELECT factor_value, unit, category FROM emission_factors WHERE subcategory = ?",
        (subcategory,),
    ).fetchone()
    if row:
        return row["factor_value"], row["unit"], row["category"]
    return None, None, None


# ------------------------------------------------
# Init DB once (Flask 3 compatible)
# ------------------------------------------------

db_initialized = False

@app.before_request
def setup_database():
    global db_initialized
    if not db_initialized:
        if not os.path.exists(DATABASE):
            open(DATABASE, "a").close()
        init_db()
        db_initialized = True


# ------------------------------------------------
# Auth helpers
# ------------------------------------------------

def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access that page.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapped


def get_current_user():
    if "user_id" not in session:
        return None
    db = get_db()
    return db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()


# ------------------------------------------------
# Badges / stats helpers
# ------------------------------------------------

def compute_badges_for_user(user_id):
    db = get_db()
    rows = db.execute(
        "SELECT * FROM calculations WHERE user_id = ? ORDER BY datetime(created_at) ASC",
        (user_id,),
    ).fetchall()
    if not rows:
        return []

    badges = []

    total_entries = len(rows)
    min_emission = min(r["total_emission_kg"] for r in rows)

    # Simple badge rules
    badges.append("First Step")  # at least one entry

    if total_entries >= 7:
        badges.append("Consistent Tracker")

    if min_emission < 100:
        badges.append("Low Impact Hero")

    # Streak of last 3 days with relatively low emission
    recent = rows[-3:]
    if all(r["total_emission_kg"] <= 200 for r in recent) and len(recent) == 3:
        badges.append("Green Streak")

    return badges


# ------------------------------------------------
# Routes
# ------------------------------------------------

@app.route("/")
def index():
    """Homepage with modern UI"""
    user = get_current_user()
    latest_calc = None
    recent_calcs = []
    badges = []

    if user:
        db = get_db()
        latest_calc = db.execute(
            "SELECT * FROM calculations WHERE user_id = ? ORDER BY datetime(created_at) DESC LIMIT 1",
            (user["id"],),
        ).fetchone()

        recent_calcs = db.execute(
            "SELECT * FROM calculations WHERE user_id = ? ORDER BY datetime(created_at) DESC LIMIT 5",
            (user["id"],),
        ).fetchall()

        badges = compute_badges_for_user(user["id"])

    return render_template(
        "index.html",
        user=user,
        latest_calc=latest_calc,
        recent_calcs=recent_calcs,
        badges=badges,
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not name or not email or not password:
            flash("Please fill all fields.", "danger")
            return redirect(url_for("register"))

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("register"))

        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (name, email, generate_password_hash(password), datetime.utcnow().isoformat()),
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash("Email already registered.", "danger")
            return redirect(url_for("register"))

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash("Logged in successfully.", "success")
            return redirect(url_for("index"))

        flash("Invalid email or password.", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ------------------------------------------------
# Calculate (daily log)
# ------------------------------------------------

@app.route("/calculate", methods=["GET", "POST"])
def calculate():
    user = get_current_user()
    if request.method == "POST":
        form = request.form
        db = get_db()

        def f(name):
            try:
                return float(form.get(name, 0) or 0)
            except ValueError:
                return 0.0

        car_km = f("car_km")
        bike_km = f("bike_km")
        bus_km = f("bus_km")
        metro_km = f("metro_km")
        flight_km = f("flight_km")

        electricity_kwh = f("electricity_kwh")
        lpg_cylinders = f("lpg_cylinders")

        diet_type = form.get("diet_type", "veg")

        total = 0.0
        details = []

        def add(sub, value, display_unit):
            nonlocal total
            if value <= 0:
                return
            factor, factor_unit, cat = get_emission_factor(sub)
            if factor is None:
                return
            emission = value * factor
            total += emission
            details.append(
                {
                    "category": cat,
                    "subcategory": sub,
                    "input_value": value,
                    "unit": display_unit,
                    "emission_kg": emission,
                }
            )

        # Transport
        add("car_petrol", car_km, "km")
        add("bike_petrol", bike_km, "km")
        add("bus", bus_km, "km")
        add("metro", metro_km, "km")
        add("flight_short", flight_km, "km")

        # Home energy
        add("electricity_grid", electricity_kwh, "kWh")
        add("lpg_cylinder", lpg_cylinders, "cylinders")

        # Diet (fixed per month factor, but we treat as "today's share")
        factor, unit, cat = get_emission_factor("diet_" + diet_type)
        if factor is not None:
            # very rough daily share: divide monthly factor by 30
            daily_diet = factor / 30.0
            total += daily_diet
            details.append(
                {
                    "category": cat,
                    "subcategory": "diet_" + diet_type,
                    "input_value": 1,
                    "unit": "day",
                    "emission_kg": daily_diet,
                }
            )

        # Save calculation as a daily log
        now_iso = datetime.utcnow().isoformat()
        cur = db.execute(
            """
            INSERT INTO calculations (user_id, total_emission_kg, period_type, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (user["id"] if user else None, total, "daily", now_iso),
        )
        calc_id = cur.lastrowid

        for d in details:
            db.execute(
                """
                INSERT INTO calculation_details
                (calculation_id, category, subcategory, input_value, unit, emission_kg)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    calc_id,
                    d["category"],
                    d["subcategory"],
                    d["input_value"],
                    d["unit"],
                    d["emission_kg"],
                ),
            )
        db.commit()

        return redirect(url_for("result", calc_id=calc_id))

    return render_template("calculate.html", user=user)


# ------------------------------------------------
# Result page (per calculation / per day)
# ------------------------------------------------

@app.route("/result/<int:calc_id>")
def result(calc_id):
    user = get_current_user()
    db = get_db()

    calc = db.execute(
        "SELECT * FROM calculations WHERE id = ?", (calc_id,)
    ).fetchone()
    if not calc:
        flash("Result not found.", "danger")
        return redirect(url_for("index"))

    details = db.execute(
        "SELECT * FROM calculation_details WHERE calculation_id = ?",
        (calc_id,),
    ).fetchall()

    # Breakdown & travel stats
    breakdown = {}
    travel_emission_kg = 0.0
    travel_distance_km = 0.0

    for d in details:
        breakdown[d["category"]] = breakdown.get(d["category"], 0.0) + d["emission_kg"]
        if d["category"] == "transport":
            travel_emission_kg += d["emission_kg"]
            travel_distance_km += d["input_value"]

    total_kg = calc["total_emission_kg"]
    # approximate annual tons (scale daily to yearly)
    annual_tons = (total_kg * 365.0) / 1000.0

    # qualitative message
    if annual_tons < 2:
        msg = "Your footprint is lower than average. Great job!"
    elif annual_tons > 5:
        msg = "Your footprint is higher than average. There is good scope to improve."
    else:
        msg = "Your footprint is moderate."

    # Oxygen & water footprint
    oxygen_from_travel_kg = travel_emission_kg * 0.73  # rough chemistry relation
    water_footprint_l = total_kg * 50.0  # simple illustrative factor

    # Rough local pollution estimates (in grams) from travel emissions
    # These factors are illustrative, for educational display
    nox_g = travel_emission_kg * 0.6 * 1000.0
    pm25_g = travel_emission_kg * 0.08 * 1000.0

    # Compare with previous day for this user
    prev_diff = None
    prev_calc = None
    if user:
        prev_calc = db.execute(
            """
            SELECT * FROM calculations
            WHERE user_id = ? AND datetime(created_at) < datetime(?)
            ORDER BY datetime(created_at) DESC LIMIT 1
            """,
            (user["id"], calc["created_at"]),
        ).fetchone()

        if prev_calc:
            prev_total = prev_calc["total_emission_kg"]
            diff_kg = total_kg - prev_total
            if prev_total > 0:
                diff_pct = (diff_kg / prev_total) * 100.0
            else:
                diff_pct = 0.0
            prev_diff = {
                "prev_total": prev_total,
                "diff_kg": diff_kg,
                "diff_pct": diff_pct,
                "improved": diff_kg < 0,
            }

    badges = []
    if user:
        badges = compute_badges_for_user(user["id"])

    return render_template(
        "result.html",
        user=user,
        calc=calc,
        details=details,
        breakdown=breakdown,
        total_kg=total_kg,
        annual_tons=annual_tons,
        message=msg,
        travel_distance_km=travel_distance_km,
        oxygen_from_travel_kg=oxygen_from_travel_kg,
        water_footprint_l=water_footprint_l,
        nox_g=nox_g,
        pm25_g=pm25_g,
        prev_diff=prev_diff,
        prev_calc=prev_calc,
        badges=badges,
    )


# ------------------------------------------------
# History
# ------------------------------------------------

@app.route("/history")
@login_required
def history():
    user = get_current_user()
    db = get_db()

    carbon_rows = db.execute(
        "SELECT * FROM calculations WHERE user_id = ? ORDER BY datetime(created_at) DESC",
        (user["id"],),
    ).fetchall()

    water_rows = db.execute(
        "SELECT * FROM water_logs WHERE user_id = ? ORDER BY datetime(created_at) DESC",
        (user["id"],),
    ).fetchall()

    pollution_rows = db.execute(
        "SELECT * FROM pollution_logs WHERE user_id = ? ORDER BY datetime(created_at) DESC",
        (user["id"],),
    ).fetchall()

    return render_template(
        "history.html",
        user=user,
        calculations=carbon_rows,
        water_logs=water_rows,
        pollution_logs=pollution_rows,
    )




# ------------------------------------------------
# Calendar view
# ------------------------------------------------

@app.route("/calendar")
@login_required
def calendar_view():
    user = get_current_user()
    db = get_db()

    # current month by default
    today = date.today()
    year = int(request.args.get("year", today.year))
    month = int(request.args.get("month", today.month))

    # data per day
    rows = db.execute(
        """
        SELECT date(created_at) as d, SUM(total_emission_kg) as total_kg
        FROM calculations
        WHERE user_id = ?
          AND strftime('%Y', created_at) = ?
          AND strftime('%m', created_at) = ?
        GROUP BY date(created_at)
        """,
        (user["id"], str(year), f"{month:02d}"),
    ).fetchall()

    day_totals = {r["d"]: r["total_kg"] for r in rows}

    cal = py_calendar.Calendar(firstweekday=0)
    weeks = cal.monthdayscalendar(year, month)
    month_name = py_calendar.month_name[month]

    return render_template(
        "calendar.html",
        user=user,
        year=year,
        month=month,
        month_name=month_name,
        weeks=weeks,
        day_totals=day_totals,
    )


# ------------------------------------------------
# Pollution info / mini-calculator (front-end JS)
# ------------------------------------------------

@app.route("/pollution", methods=["GET", "POST"])
def pollution():
    user = get_current_user()
    result = None

    if request.method == "POST":
        vehicle_type = request.form.get("vehicle_type", "car")
        try:
            distance_km = float(request.form.get("distance_km") or 0)
        except ValueError:
            distance_km = 0.0

        # same factors as frontend
        co2_factors = {
            "car": 0.192,
            "bike": 0.075,
            "bus": 0.105,
            "metro": 0.041,
        }
        co2_kg = distance_km * co2_factors.get(vehicle_type, 0.0)
        nox_g = co2_kg * 0.6 * 1000.0
        pm25_g = co2_kg * 0.08 * 1000.0

        result = {
            "vehicle_type": vehicle_type,
            "distance_km": distance_km,
            "co2_kg": co2_kg,
            "nox_g": nox_g,
            "pm25_g": pm25_g,
        }

        # 💾 SAVE to pollution_logs if user logged in
        if user:
            db = get_db()
            db.execute(
                """
                INSERT INTO pollution_logs
                (user_id, vehicle_type, distance_km, co2_kg, nox_g, pm25_g, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user["id"],
                    vehicle_type,
                    distance_km,
                    co2_kg,
                    nox_g,
                    pm25_g,
                    datetime.utcnow().isoformat(),
                ),
            )
            db.commit()

    return render_template("pollution.html", user=user, result=result)



# ------------------------------------------------
# Admin – emission factors
# ------------------------------------------------

@app.route("/admin/factors", methods=["GET", "POST"])
@login_required
def admin_factors():
    db = get_db()

    if request.method == "POST":
        category = request.form.get("category", "").strip()
        subcategory = request.form.get("subcategory", "").strip()
        unit = request.form.get("unit", "").strip()
        factor_value = request.form.get("factor_value", "").strip()

        if not category or not subcategory or not unit or not factor_value:
            flash("Please fill all fields.", "danger")
        else:
            try:
                factor_value = float(factor_value)
                db.execute(
                    """
                    INSERT OR REPLACE INTO emission_factors
                    (id, category, subcategory, unit, factor_value, last_updated)
                    VALUES (
                        (SELECT id FROM emission_factors WHERE subcategory = ?),
                        ?, ?, ?, ?, ?
                    )
                    """,
                    (
                        subcategory,
                        category,
                        subcategory,
                        unit,
                        factor_value,
                        datetime.utcnow().isoformat(),
                    ),
                )
                db.commit()
                flash("Factor saved.", "success")
            except ValueError:
                flash("Factor value must be a number.", "danger")

    factors = db.execute(
        "SELECT * FROM emission_factors ORDER BY category, subcategory"
    ).fetchall()

    return render_template("admin_factors.html", user=get_current_user(), factors=factors)


# ------------------------------------------------
# Run
# ------------------------------------------------
@app.route("/water", methods=["GET", "POST"])
def water_habits():
    user = get_current_user()
    result = None

    if request.method == "POST":
        form = request.form

        def f(name):
            try:
                return float(form.get(name) or 0)
            except ValueError:
                return 0.0

        # ---------- Bathing ----------
        bathed = form.get("bathed", "no")
        bath_method = form.get("bath_method", "none")
        shower_minutes = f("shower_minutes")
        bucket_count = f("bucket_count")

        # ---------- Plants ----------
        watered_plants = form.get("watered_plants", "no")
        plant_buckets = f("plant_buckets")

        # ---------- Clothes ----------
        washed_clothes = form.get("washed_clothes", "no")
        machine_loads = f("machine_loads")
        hand_buckets = f("hand_buckets")

        # ---------- Dishes ----------
        washed_dishes = form.get("washed_dishes", "no")
        dish_method = form.get("dish_method", "tap")
        dish_minutes = f("dish_minutes")
        dish_buckets = f("dish_buckets")
        dish_loads = f("dish_loads")

        # ---------- Brushing / taps ----------
        brushing_times = f("brushing_times")
        brushing_tap_on = form.get("brushing_tap_on", "no")  # yes/no

        # ---------- Toilet flush ----------
        flush_type = form.get("flush_type", "single")
        flush_count = f("flush_count")

        # ---------- Floor / house cleaning ----------
        floor_buckets = f("floor_buckets")

        # ---------- Vehicle wash ----------
        washed_vehicle = form.get("washed_vehicle", "no")
        vehicle_method = form.get("vehicle_method", "none")  # pipe/bucket
        vehicle_times = f("vehicle_times")

        # ---------- Reuse / saved water ----------
        reused_buckets = f("reused_buckets")

        total_l = 0.0
        details = []

        # Assumptions (approx):
        # (same as before)

        # Bathing
        if bathed == "yes":
            if bath_method == "shower" and shower_minutes > 0:
                shower_water = shower_minutes * 10.0
                total_l += shower_water
                details.append(("Bath (shower)", shower_water))
            elif bath_method == "bucket" and bucket_count > 0:
                bucket_water = bucket_count * 15.0
                total_l += bucket_water
                details.append(("Bath (bucket)", bucket_water))

        # Plants
        if watered_plants == "yes" and plant_buckets > 0:
            plant_water = plant_buckets * 10.0
            total_l += plant_water
            details.append(("Watering plants", plant_water))

        # Clothes
        if washed_clothes == "yes":
            if machine_loads > 0:
                machine_water = machine_loads * 70.0
                total_l += machine_water
                details.append(("Washing machine", machine_water))
            if hand_buckets > 0:
                hand_water = hand_buckets * 15.0
                total_l += hand_water
                details.append(("Hand washing clothes", hand_water))

        # Dishes
        if washed_dishes == "yes":
            if dish_method == "tap" and dish_minutes > 0:
                dish_water = dish_minutes * 6.0
                total_l += dish_water
                details.append(("Washing dishes (running tap)", dish_water))
            elif dish_method == "bucket" and dish_buckets > 0:
                dish_water = dish_buckets * 10.0
                total_l += dish_water
                details.append(("Washing dishes (bucket)", dish_water))
            elif dish_method == "dishwasher" and dish_loads > 0:
                dish_water = dish_loads * 15.0
                total_l += dish_water
                details.append(("Dishwasher", dish_water))

        # Brushing
        if brushing_times > 0:
            if brushing_tap_on == "yes":
                brush_water = brushing_times * 6.0
                details.append(("Brushing (tap on)", brush_water))
            else:
                brush_water = brushing_times * 1.0
                details.append(("Brushing (tap off / mug)", brush_water))
            total_l += brush_water

        # Toilet flush
        if flush_count > 0:
            if flush_type == "single":
                flush_water = flush_count * 6.0
            else:
                flush_water = flush_count * 4.0
            total_l += flush_water
            details.append(("Toilet flush", flush_water))

        # Floor cleaning
        if floor_buckets > 0:
            floor_water = floor_buckets * 10.0
            total_l += floor_water
            details.append(("Floor cleaning / mopping", floor_water))

        # Vehicle wash
        if washed_vehicle == "yes" and vehicle_times > 0:
            if vehicle_method == "pipe":
                vehicle_water = vehicle_times * 200.0
                details.append(("Vehicle wash (pipe)", vehicle_water))
            elif vehicle_method == "bucket":
                vehicle_water = vehicle_times * 60.0
                details.append(("Vehicle wash (buckets)", vehicle_water))
            else:
                vehicle_water = 0.0
            total_l += vehicle_water

        # Reused / saved water
        saved_l = 0.0
        if reused_buckets > 0:
            saved_l = reused_buckets * 10.0
            total_l -= saved_l
            details.append(("Reused water (saved)", -saved_l))

        if total_l < 0:
            total_l = 0.0

        # Motivational message
        if total_l == 0:
            message = "Extremely low reported water use today – this might mean it was a light day."
            encouragement = "Even on light days, keep the habit of turning taps off and reusing water when possible."
        elif total_l <= 100:
            message = "Nice! Your water use seems quite mindful today. 💧"
            if saved_l > 0:
                encouragement = f"You reused around {saved_l:.0f} L of water – that’s amazing! Keep it up."
            else:
                encouragement = "Try reusing grey water (AC water, RO reject, etc.) next time to go even further."
        elif total_l <= 200:
            message = "Your water use is moderate today."
            encouragement = "Shorter showers, full machine loads, and avoiding running taps while soaping can easily reduce this."
        else:
            message = "Your water use seems on the higher side today."
            encouragement = "Don’t feel bad – this is awareness, not judgement. Tomorrow you can try: bucket baths, turning off taps while brushing, and using full washing loads."

        result = {
            "total_l": total_l,
            "details": details,
            "message": message,
            "encouragement": encouragement,
            "saved_l": saved_l,
        }

        # 💾 SAVE to water_logs if user is logged in
        if user:
            db = get_db()
            db.execute(
                """
                INSERT INTO water_logs (user_id, total_l, saved_l, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (user["id"], total_l, saved_l, datetime.utcnow().isoformat()),
            )
            db.commit()

    return render_template("water.html", user=user, result=result)


if __name__ == "__main__":
    app.run(debug=True)
