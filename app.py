from flask import Flask, render_template, request, redirect, url_for, session
from pymongo import MongoClient
import bcrypt
from datetime import datetime

app = Flask(__name__)
app.secret_key = "testing"

def get_db():
    client = MongoClient("mongodb://localhost:27017/nuerosense_db") # ROSHINI : Update with your MongoDB connection string
    db = client["total_records"]
    return db

db = get_db()
records = db["register"]
game_history = db["game_history"]

@app.route("/")
def pre_neurosense():
    return render_template("pre-neurosense.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if "email" in session:
        return redirect(url_for("dashboard"))

    message = ""

    if request.method == "POST":
        fullname = request.form.get("fullname")
        email = request.form.get("email")
        password1 = request.form.get("password1")
        password2 = request.form.get("password2")

        if not all([fullname, email, password1, password2]):
            message = "All fields are required"
            return render_template("Signup.html", message=message)

        if password1 != password2:
            message = "Passwords do not match"
            return render_template("Signup.html", message=message)

        if records.find_one({"email": email}):
            message = "Email already exists"
            return render_template("Signup.html", message=message)

        hashed_pw = bcrypt.hashpw(password1.encode("utf-8"), bcrypt.gensalt())

        records.insert_one({
            "name": fullname,
            "email": email,
            "password": hashed_pw
        })

        session["email"] = email
        return redirect(url_for("dashboard"))

    return render_template("Signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if "email" in session:
        return redirect(url_for("dashboard"))

    message = ""

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = records.find_one({"email": email})

        if not user:
            message = "Email not found"
        elif not bcrypt.checkpw(password.encode("utf-8"), user["password"]):
            message = "Incorrect password"
        else:
            session["email"] = email
            return redirect(url_for("dashboard"))

    return render_template("neurosense_login.html", message=message)

@app.route("/dashboard")
def dashboard():
    if "email" not in session:
        return redirect(url_for("login"))

    return render_template("index.html", email=session["email"])

@app.route("/logout")
def logout():
    session.pop("email", None)
    session.clear()
    return redirect(url_for("pre_neurosense"))

@app.route("/memory-challenge")
def memory_challenge():
    if "email" not in session:
        return redirect(url_for("login"))
    return render_template("MemoryChallenge/MemoryChallenge.html")

@app.route("/3-word-recall")
def three_word_recall():
    if "email" not in session:
        return redirect(url_for("login"))
    return render_template("MemoryChallenge/3WordRecall.html")

@app.route("/memory-card-game")
def memory_card_game():
    if "email" not in session:
        return redirect(url_for("login"))
    return render_template("MemoryChallenge/MemoryCardGame.html")

@app.route("/echo-recall")
def echo_recall():
    if "email" not in session:
        return redirect(url_for("login"))
    return render_template("MemoryChallenge/EchoRecall.html")

@app.route("/story-snapback")
def story_snapback():
    if "email" not in session:
        return redirect(url_for("login"))
    return render_template("MemoryChallenge/StorySnapback.html")

@app.route("/memory-map")
def memory_map():
    if "email" not in session:
        return redirect(url_for("login"))
    return render_template("MemoryChallenge/MemoryMap.html")

@app.route("/save_score", methods=["POST"])
def save_score():
    if "email" not in session:
        return {"error": "Not logged in"}, 401

    data = request.get_json()
    game_name = data.get("game_name")
    score = data.get("score")

    if not game_name or score is None:
        return {"error": "Missing game_name or score"}, 400

    game_history.insert_one({
        "email": session["email"],
        "game_name": game_name,
        "score": score,
        "timestamp": datetime.utcnow()
    })

    return {"message": "Score saved successfully"}, 200

@app.route("/games")
def games():
    if "email" not in session:
        return redirect(url_for("login"))
    return render_template("games.html")

@app.route("/progress")
def progress():
    if "email" not in session:
        return redirect(url_for("login"))
    return render_template("progress.html")

@app.route("/get_game_history", methods=["GET"])
def get_game_history():
    if "email" not in session:
        return {"error": "Not logged in"}, 401

    history = list(game_history.find(
        {"email": session["email"]},
        {"_id": 0, "email": 0}
    ).sort("timestamp", -1))

    return {"history": history}, 200

@app.route("/get_progress", methods=["GET"])
def get_progress():
    if "email" not in session:
        return {"error": "Not logged in"}, 401

    history = list(game_history.find(
        {"email": session["email"]},
        {"_id": 0}
    ).sort("timestamp", 1))

    progress = {}
    for entry in history:
        game = entry["game_name"]
        if game not in progress:
            progress[game] = {
                "scores": [],
                "dates": [],
                "total_games": 0,
                "best_score": 0,
                "average_score": 0
            }

        progress[game]["scores"].append(entry["score"])
        progress[game]["dates"].append(entry["timestamp"].strftime("%m/%d"))
        progress[game]["total_games"] += 1
        progress[game]["best_score"] = max(progress[game]["best_score"], entry["score"])

    for game in progress:
        scores = progress[game]["scores"]
        progress[game]["average_score"] = sum(scores) / len(scores) if scores else 0

    return {"progress": progress}, 200

@app.route("/privacy")
def privacy():
    return render_template("privacy.html")

@app.route("/terms")
def terms():
    return render_template("terms.html")

@app.route("/contact")
def contact():
    return render_template("contact.html")

if __name__ == "__main__":
    app.run(debug=True)
