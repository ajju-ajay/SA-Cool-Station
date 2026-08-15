from flask import Flask, render_template, request, redirect, url_for, session
from dotenv import load_dotenv
import os
load_dotenv()
from database import (
    init_database,
    create_booking,
    get_all_bookings,
    update_booking_status,
    get_booking_by_id_and_phone,
    get_booking_counts,
    create_chat_message,
    get_chat_messages,
    get_all_chat_messages,
    get_unread_chat_count,
    mark_chat_messages_read
)


app = Flask(__name__)

app.secret_key = "YOUR_NEW_PRIVATE_KEY"
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
# =========================
# INITIALIZE DATABASE
# =========================

init_database()


# =========================
# HOME
# =========================

@app.route("/")
def home():
    return render_template("index.html")


# =========================
# CUSTOMER BOOKING
# =========================

@app.route("/book", methods=["GET", "POST"])
def book():

    if request.method == "POST":

        name = request.form["name"]
        phone = request.form["phone"]
        service = request.form["service"]
        problem = request.form["problem"]
        address = request.form["address"]
        booking_date = request.form["booking_date"]
        booking_time = request.form["booking_time"]

        booking_id = create_booking(
            name,
            phone,
            service,
            problem,
            address,
            booking_date,
            booking_time
        )

        return render_template(
            "success.html",
            name=name,
            booking_id=booking_id
        )

    return render_template("booking.html")


# =========================
# CUSTOMER TRACKING
# =========================

@app.route("/track", methods=["GET", "POST"])
def track_booking():

    booking = None
    error = None

    if request.method == "POST":

        booking_id = request.form["booking_id"]
        phone = request.form["phone"]

        booking = get_booking_by_id_and_phone(
            booking_id,
            phone
        )

        if booking is None:

            error = (
                "Booking not found. "
                "Please check your Booking ID and phone number."
            )

    return render_template(
        "track.html",
        booking=booking,
        error=error
    )


# =========================
# CUSTOMER CHAT
# =========================

@app.route("/chat", methods=["GET", "POST"])
def chat():

    messages = []
    name = ""
    phone = ""

    if request.method == "POST":

        name = request.form["name"]
        phone = request.form["phone"]
        message = request.form["message"]

        create_chat_message(
            name,
            phone,
            message,
            "Customer"
        )

        return redirect(
            url_for(
                "chat",
                phone=phone
            )
        )

    phone = request.args.get("phone", "")

    if phone:

        messages = get_chat_messages(phone)

        if messages:
            name = messages[0]["name"]

    return render_template(
        "chat.html",
        messages=messages,
        name=name,
        phone=phone
    )
# =========================
# CUSTOMER CHAT MESSAGES API
# =========================

@app.route("/customer/chat/messages")
def customer_chat_messages():

    phone = request.args.get("phone", "")

    if not phone:
        return {"messages": []}

    messages = get_chat_messages(phone)

    return {
        "messages": [
            {
                "name": message["name"],
                "phone": message["phone"],
                "message": message["message"],
                "sender": message["sender"]
            }
            for message in messages
        ]
    }
# =========================
# CUSTOMER DASHBOARD
# =========================

@app.route("/customer/dashboard", methods=["GET", "POST"])
def customer_dashboard():

    if not session.get("customer_logged_in"):

        return redirect(
            url_for("customer_login")
        )

    phone = session.get("customer_phone")
    name = session.get("customer_name")

    if request.method == "POST":

        message = request.form["message"]

        create_chat_message(
            name,
            phone,
            message,
            "Customer"
        )

        return redirect(
            url_for("customer_dashboard")
        )

    all_bookings = get_all_bookings()

    bookings = [
        booking
        for booking in all_bookings
        if booking["phone"] == phone
    ]

    messages = get_chat_messages(phone)

    return render_template(
        "customer_dashboard.html",
        name=name,
        phone=phone,
        bookings=bookings,
        messages=messages
    )
# =========================
# CUSTOMER LOGOUT
# =========================

@app.route("/customer/logout")
def customer_logout():

    session.pop("customer_logged_in", None)
    session.pop("customer_phone", None)
    session.pop("customer_name", None)

    return redirect(
        url_for("customer_login")
    )

# =========================
# CUSTOMER LOGIN
# =========================

@app.route("/customer/login", methods=["GET", "POST"])
def customer_login():

    if request.method == "POST":

        phone = request.form["phone"].strip()

        # Find customer bookings
        bookings = get_all_bookings()

        customer_bookings = [
            booking
            for booking in bookings
            if booking["phone"] == phone
        ]

        # Also allow customers who have only chatted
        messages = get_chat_messages(phone)

        if not customer_bookings and not messages:

            return render_template(
                "customer_login.html",
                error="Phone number not found. Please book a service first."
            )

        # Get customer name
        if customer_bookings:

            name = customer_bookings[0]["name"]

        else:

            name = messages[0]["name"]

        session["customer_logged_in"] = True
        session["customer_phone"] = phone
        session["customer_name"] = name

        return redirect(
            url_for("customer_dashboard")
        )

    return render_template(
        "customer_login.html"
    )
# =========================
# ADMIN LOGIN
# =========================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if (
            username == ADMIN_USERNAME
            and password == ADMIN_PASSWORD
        ):

            session["admin_logged_in"] = True

            return redirect(
                url_for("admin")
            )

        return render_template(
            "admin_login.html",
            error="Invalid username or password."
        )

    return render_template(
        "admin_login.html"
    )
# =========================
# ADMIN CHAT MESSAGES API
# =========================

@app.route("/admin/chat/messages")
def admin_chat_messages():

    if not session.get("admin_logged_in"):
        return {"error": "Unauthorized"}, 401

    phone = request.args.get("phone", "")

    if not phone:
        return {"messages": []}

    messages = get_chat_messages(phone)

    return {
        "messages": [
            {
                "name": message["name"],
                "phone": message["phone"],
                "message": message["message"],
                "sender": message["sender"]
            }
            for message in messages
        ]
    }


# =========================
# ADMIN DASHBOARD
# =========================

@app.route("/admin")
def admin():

    if not session.get("admin_logged_in"):

        return redirect(
            url_for("admin_login")
        )

    bookings = get_all_bookings()
    counts = get_booking_counts()

    all_messages = get_all_chat_messages()

    customers = {}

    for message in all_messages:
        customers[message["phone"]] = {
            "name": message["name"],
            "phone": message["phone"]
        }

    unread_count = get_unread_chat_count()

    return render_template(
        "admin.html",
        bookings=bookings,
        counts=counts,
        customers=customers.values(),
        unread_count=unread_count
    )

# =========================
# ADMIN CHAT
# =========================

@app.route("/admin/chat", methods=["GET", "POST"])
def admin_chat():

    if not session.get("admin_logged_in"):

        return redirect(
            url_for("admin_login")
        )

    if request.method == "POST":

        name = request.form["name"]
        phone = request.form["phone"]
        message = request.form["message"]

        create_chat_message(
            name,
            phone,
            message,
            "Mechanic"
        )

        return redirect(
            url_for(
                "admin_chat",
                phone=phone
            )
        )

    phone = request.args.get(
        "phone",
        ""
    )

    messages = []

    if phone:

        messages = get_chat_messages(
            phone
        )

        # Mark customer messages as read
        mark_chat_messages_read(
            phone
        )

    all_messages = get_all_chat_messages()

    customers = {}

    for message in all_messages:

        customers[message["phone"]] = {
            "name": message["name"],
            "phone": message["phone"]
        }

    unread_count = get_unread_chat_count()

    return render_template(
        "admin_chat.html",
        messages=messages,
        customers=customers.values(),
        selected_phone=phone,
        unread_count=unread_count
    )


# =========================
# UPDATE BOOKING STATUS
# =========================

@app.route(
    "/admin/booking/<int:booking_id>/<status>"
)
def update_status(
    booking_id,
    status
):

    if not session.get("admin_logged_in"):

        return redirect(
            url_for("admin_login")
        )

    allowed_statuses = [
        "Accepted",
        "Rejected",
        "In Progress",
        "Completed"
    ]

    if status in allowed_statuses:

        update_booking_status(
            booking_id,
            status
        )

    return redirect(
        url_for("admin")
    )


# =========================
# ADMIN LOGOUT
# =========================

@app.route("/admin/logout")
def admin_logout():

    session.clear()

    return redirect(
        url_for("admin_login")
    )


# =========================
# START SERVER
# =========================
if __name__ == "__main__":

    app.run(debug=False)