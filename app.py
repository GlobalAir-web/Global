from flask import Flask, render_template, request, jsonify, session, redirect, url_for, abort
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import os
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables from .env file
load_dotenv()

# ==============================
# APP CONFIG
# ==============================

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = os.environ["FLASK_SECRET_KEY"]

# ==============================
# DATABASE CONFIGURATION
# ==============================

MONGO_URI = os.environ["MONGO_URI"]

client = None
db = None
contact_collection = None
enquiry_collection = None

# ==============================
# MONGODB CONNECTION
# ==============================

def connect_to_mongodb():
    """Initialize MongoDB connection"""
    global client, db, contact_collection, enquiry_collection
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        # Verify connection
        client.admin.command('ping')
        db = client["shastikaDB"]

        contact_collection = db["contact_messages"]
        enquiry_collection = db["product_enquiries"]

        print("✓ MongoDB connected successfully")
        return True

    except (ConnectionFailure, ServerSelectionTimeoutError) as e:
        print(f"✗ MongoDB connection failed: {e}")
        raise SystemExit("MongoDB is required. Please check your MONGO_URI and try again.")
    except Exception as e:
        print(f"✗ Unexpected error connecting to MongoDB: {e}")
        raise SystemExit("MongoDB is required. Please check your MONGO_URI and try again.")

# Initialize MongoDB on startup
print("\n" + "="*50)
print("DATABASE INITIALIZATION")
print("="*50)
connect_to_mongodb()
print("="*50 + "\n")

# ==============================
# WEBSITE ROUTES
# ==============================

@app.route("/")
def final():
    return render_template("home.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/products")
def products():
    return render_template("products.html")

@app.route("/home")
def home():
    return render_template("home.html")

@app.route("/countries")
def countries():
    return render_template("countries.html")

@app.route("/awards")
def awards():
    return render_template("awards.html")

@app.route("/team")
def team():
    return render_template("team.html")

@app.route("/contact")
def contact():
    return render_template("contact.html")

@app.route("/location")
def location():
    return render_template("location.html")

@app.route("/gallery")
def gallery():
    return render_template("gallery.html")

# ==============================
# DYNAMIC PRODUCT PAGES
# ==============================

@app.route("/product/<product_name>")
def product_page(product_name):
    from jinja2 import TemplateNotFound
    try:
        return render_template(f"products/{product_name}.html")
    except TemplateNotFound:
        abort(404)

# ==============================
# CONTACT FORM API
# ==============================

@app.route("/submit_contact", methods=["POST"])
def submit_contact():
    try:
        data = request.json
        name = data.get("name")
        email = data.get("email")
        phone = data.get("phone")
        subject = data.get("subject")
        message = data.get("message")

        contact_collection.insert_one({
            "name": name,
            "email": email,
            "phone": phone,
            "subject": subject,
            "message": message,
            "created_at": datetime.utcnow()
        })

        return jsonify({"status": "success"})
    except Exception as e:
        print(f"Error inserting contact: {e}")
        return jsonify({"status": "error", "message": "An internal error occurred"}), 500

# ==============================
# PRODUCT ENQUIRY API
# ==============================

@app.route("/submit_enquiry", methods=["POST"])
def submit_enquiry():
    try:
        data = request.json
        product = data.get("product")
        name = data.get("name")
        country = data.get("country")
        phone = data.get("phone")
        email = data.get("email")

        enquiry_collection.insert_one({
            "product": product,
            "name": name,
            "country": country,
            "phone": phone,
            "email": email,
            "created_at": datetime.utcnow()
        })

        return jsonify({"status": "success"})
    except Exception as e:
        print(f"Error inserting enquiry: {e}")
        return jsonify({"status": "error", "message": "An internal error occurred"}), 500

# ==============================
# ADMIN LOGIN
# ==============================

@app.route("/admin_login", methods=["POST"])
def admin_login():
    data = request.json

    ADMIN_EMAIL = os.environ["ADMIN_EMAIL"]
    ADMIN_PASS = os.environ["ADMIN_PASS"]

    if data.get("email") == ADMIN_EMAIL and data.get("password") == ADMIN_PASS:
        session["admin"] = True
        return jsonify({"status": "ok"})

    return jsonify({"status": "fail"}), 401

# ==============================
# ADMIN PANEL PAGE
# ==============================

@app.route("/admin")
def admin_panel():
    return render_template("admin.html")

# ==============================
# ADMIN DATA APIs
# ==============================

@app.route("/admin/messages")
def admin_messages():
    if not session.get("admin"):
        return jsonify([]), 401

    try:
        msgs = contact_collection.find().sort("_id", -1)
        messages = [
            {
                "name": m["name"],
                "email": m["email"],
                "phone": m.get("phone", ""),
                "subject": m.get("subject", ""),
                "message": m["message"],
                "created_at": m.get("created_at", "").isoformat() if m.get("created_at") else ""
            } for m in msgs
        ]
        return jsonify(messages)
    except Exception as e:
        print(f"Error fetching messages: {e}")
        return jsonify([]), 500

@app.route("/admin/enquiries")
def admin_enquiries():
    if not session.get("admin"):
        return jsonify([]), 401

    try:
        enqs = enquiry_collection.find().sort("_id", -1)
        enquiries = [
            {
                "product": e["product"],
                "name": e["name"],
                "country": e.get("country", ""),
                "phone": e.get("phone", ""),
                "email": e["email"],
                "created_at": e.get("created_at", "").isoformat() if e.get("created_at") else ""
            } for e in enqs
        ]
        return jsonify(enquiries)
    except Exception as e:
        print(f"Error fetching enquiries: {e}")
        return jsonify([]), 500

# ==============================
# ADMIN LOGOUT
# ==============================

@app.route("/admin_logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_panel"))

# ==============================
# CUSTOM 404
# ==============================

@app.errorhandler(404)
def page_not_found(e):
    return "<h1>404 - Page Not Found</h1>", 404

# ==============================
# RUN SERVER
# ==============================

if __name__ == "__main__":
    app.run(debug=os.getenv("DEBUG", "False") == "True")