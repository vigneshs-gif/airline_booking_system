import os
import qrcode
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "skywings_secret_key"

# ---------------- DATABASE CONFIG ----------------

basedir = os.path.abspath(os.path.dirname(__file__))

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(basedir, "skywings.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ---------------- DATABASE MODELS ----------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True)
    email = db.Column(db.String(120), unique=True)
    password = db.Column(db.String(200))
    is_admin = db.Column(db.Boolean, default=False)


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer)

    airline = db.Column(db.String(100))
    source = db.Column(db.String(100))
    destination = db.Column(db.String(100))

    seat = db.Column(db.String(10))
    date = db.Column(db.String(20))

    price = db.Column(db.Integer)


# ---------------- CREATE DATABASE ----------------

with app.app_context():
    db.create_all()

    admin = User.query.filter_by(username="admin").first()

    if not admin:
        admin_user = User(
            username="admin",
            email="admin@skywings.com",
            password=generate_password_hash("admin123"),
            is_admin=True
        )

        db.session.add(admin_user)
        db.session.commit()


# ---------------- HOME ----------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------- LOGIN PAGE ----------------

@app.route("/login")
def login():
    return render_template("login.html")


# ---------------- AUTH SYSTEM ----------------

@app.route("/auth", methods=["POST"])
def auth():

    mode = request.form.get("mode")
    username = request.form.get("username")
    email = request.form.get("email")
    password = request.form.get("password")

    if mode == "signup":

        if User.query.filter_by(username=username).first():
            flash("Username already exists!", "danger")
            return redirect("/login")

        if User.query.filter_by(email=email).first():
            flash("Email already exists!", "danger")
            return redirect("/login")

        new_user = User(
            username=username,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Account created successfully!", "success")
        return redirect("/login")

    user = User.query.filter_by(username=username).first()

    if user and check_password_hash(user.password, password):

        session["user"] = user.username
        session["user_id"] = user.id
        session["is_admin"] = user.is_admin

        flash("Login successful!", "success")
        return redirect("/")

    flash("Invalid username or password", "danger")
    return redirect("/login")


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():

    session.clear()
    flash("Logged out successfully", "success")

    return redirect("/")


# ---------------- AIRPORT DATABASE ----------------

AIRPORTS = {
    "bangalore": "BLR",
    "delhi": "DEL",
    "mumbai": "BOM",
    "chennai": "MAA",
    "hyderabad": "HYD",
    "kolkata": "CCU",
    "goa": "GOI",
    "kochi": "COK",

    "dubai": "DXB",
    "doha": "DOH",
    "singapore": "SIN",
    "bangkok": "BKK",
    "tokyo": "HND",
    "seoul": "ICN",
    "kuala lumpur": "KUL",

    "london": "LHR",
    "paris": "CDG",
    "frankfurt": "FRA",
    "amsterdam": "AMS",
    "madrid": "MAD",
    "rome": "FCO",

    "new york": "JFK",
    "los angeles": "LAX",
    "chicago": "ORD",
    "san francisco": "SFO",

    "sydney": "SYD",
    "melbourne": "MEL"
}


# ---------------- SEARCH ROUTE ----------------

@app.route("/search", methods=["POST"])
def search():

    source = request.form["source"].lower().strip()
    destination = request.form["destination"].lower().strip()
    date = request.form["date"]

    source = source.split("(")[0].strip()
    destination = destination.split("(")[0].strip()

    if source not in AIRPORTS or destination not in AIRPORTS:
        flash("Location not supported. Please enter a valid airport city.", "danger")
        return redirect("/")

    flights = [
        {"airline":"Indigo","price":4500},
        {"airline":"Air India","price":5200},
        {"airline":"Emirates","price":32000}
    ]

    return render_template(
        "results.html",
        flights=flights,
        source=source.title(),
        destination=destination.title(),
        date=date
    )


# ---------------- SELECT SEAT ----------------

@app.route("/select-seat")
def seat():

    airline = request.args.get("airline")
    price = request.args.get("price")
    source = request.args.get("source")
    destination = request.args.get("destination")
    date = request.args.get("date")

    return render_template(
        "seat.html",
        airline=airline,
        price=price,
        source=source,
        destination=destination,
        date=date
    )


# ---------------- PAYMENT PAGE ----------------

@app.route("/payment", methods=["POST"])
def payment():

    airline = request.form["airline"]
    price = request.form["price"]
    source = request.form["source"]
    destination = request.form["destination"]
    seat = request.form["seat"]
    date = request.form["date"]

    return render_template(
        "payment.html",
        airline=airline,
        price=price,
        source=source,
        destination=destination,
        seat=seat,
        date=date
    )


# ---------------- SUCCESS PAGE ----------------

@app.route("/success", methods=["POST"])
def success():

    if "user_id" not in session:
        flash("Please login first", "danger")
        return redirect("/login")

    airline = request.form["airline"]
    source = request.form["source"]
    destination = request.form["destination"]
    seat = request.form["seat"]
    date = request.form["date"]
    price = request.form["price"]

    # -------- CHECK SEAT ALREADY BOOKED --------

    existing = Booking.query.filter_by(
        airline=airline,
        source=source,
        destination=destination,
        date=date,
        seat=seat
    ).first()

    if existing:
        flash("Seat already booked. Please choose another seat.", "danger")
        return redirect("/")

    # -------- SAVE BOOKING --------

    booking = Booking(
        user_id=session["user_id"],
        airline=airline,
        source=source,
        destination=destination,
        seat=seat,
        date=date,
        price=price
    )

    db.session.add(booking)
    db.session.commit()

    # -------- QR CODE --------

    qr_data = f"""
    SkyWings Ticket
    Booking ID: {booking.id}
    Airline: {airline}
    Route: {source} -> {destination}
    Date: {date}
    Seat: {seat}
    Price: ₹{price}
    """

    qr = qrcode.make(qr_data)

    qr_path = f"static/qr_{booking.id}.png"
    qr.save(qr_path)

    return render_template(
        "success.html",
        booking_id=booking.id,
        airline=airline,
        source=source,
        destination=destination,
        seat=seat,
        date=date,
        price=price,
        qr_code=f"qr_{booking.id}.png"
    )


# ---------------- MY BOOKINGS ----------------

@app.route("/bookings")
def my_bookings():

    if "user_id" not in session:
        return redirect("/login")

    bookings = Booking.query.filter_by(user_id=session["user_id"]).all()

    return render_template("bookings.html", user_bookings=bookings)


# ---------------- ADMIN PANEL ----------------

@app.route("/admin")
def admin():

    if "is_admin" not in session or not session["is_admin"]:
        return "Access Denied"

    users = User.query.all()
    bookings = Booking.query.all()

    return render_template(
        "admin.html",
        users=users,
        bookings=bookings
    )


# ---------------- RUN SERVER ----------------

if __name__ == "__main__":
    app.run(debug=True)