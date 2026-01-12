from flask import Flask, render_template, request, redirect, url_for, session
from pymongo import MongoClient
import bcrypt
from datetime import datetime

# ------------------ APP CONFIG ------------------
app = Flask(__name__)
app.secret_key = "testing-secret-key"


# ------------------ DATABASE ------------------
def get_db():
    client = MongoClient("mongodb://localhost:27017/")
    return client["neurosense_db"]

db = get_db()
users_col = db["users"]
game_history_col = db["game_history"]


# ------------------ AUTH PAGES ------------------
@app.route("/")
def pre_neurosense():
    return render_template("pre-neurosense.html")


@app.route("/signup.html")
def signup_html():
    return redirect(url_for("signup"))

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

        if users_col.find_one({"email": email}):
            message = "Email already exists"
            return render_template("Signup.html", message=message)

        hashed_pw = bcrypt.hashpw(password1.encode(), bcrypt.gensalt())

        users_col.insert_one({
            "name": fullname,
            "email": email,
            "password": hashed_pw,
            "created_at": datetime.now()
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

        user = users_col.find_one({"email": email})

        if not user:
            message = "Email not found"
        elif not bcrypt.checkpw(password.encode(), user["password"]):
            message = "Incorrect password"
        else:
            session["email"] = email
            return redirect(url_for("dashboard"))

    return render_template("neurosense_login.html", message=message)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("pre_neurosense"))


# ------------------ DASHBOARD ------------------
@app.route("/dashboard")
def dashboard():
    if "email" not in session:
        return redirect(url_for("login"))
    return render_template("index.html", email=session["email"])


# ------------------ GAME PAGES ------------------
@app.route("/games")
def games():
    if "email" not in session:
        return redirect(url_for("login"))
    return render_template("games.html")


@app.route("/memory-challenge")
def memory_challenge():
    return render_template("MemoryChallenge/MemoryChallenge.html")


@app.route("/3-word-recall")
def three_word_recall():
    return render_template("MemoryChallenge/3WordRecall.html")


@app.route("/memory-card-game")
def memory_card_game():
    return render_template("MemoryChallenge/MemoryCardGame.html")


@app.route("/echo-recall")
def echo_recall():
    return render_template("MemoryChallenge/EchoRecall.html")


@app.route("/story-snapback")
def story_snapback():
    return render_template("MemoryChallenge/StorySnapback.html")


@app.route("/memory-map")
def memory_map():
    return render_template("MemoryChallenge/MemoryMap.html")


# ------------------ SAVE SCORE (COMMON FOR ALL GAMES) ------------------
@app.route("/save_score", methods=["POST"])
def save_score():
    if "email" not in session:
        return {"error": "Not logged in"}, 401

    data = request.get_json()
    game_name = data.get("game_name")
    score = data.get("score")

    if not game_name or score is None:
        return {"error": "Invalid data"}, 400

    user = users_col.find_one({"email": session["email"]})

    game_history_col.insert_one({
        "user_id": user["_id"],
        "game_name": game_name,
        "score": score,
        "played_at": datetime.now()
    })

    return {"message": "Score saved"}, 200


# ------------------ GAME HISTORY ------------------
@app.route("/get_game_history")
def get_game_history():
    if "email" not in session:
        return {"error": "Not logged in"}, 401

    user = users_col.find_one({"email": session["email"]})

    history = list(game_history_col.find(
        {"user_id": user["_id"]},
        {"_id": 0, "user_id": 0}
    ).sort("played_at", -1))

    return {"history": history}, 200


# ------------------ PROGRESS (COMPUTED, NOT STORED) ------------------
@app.route("/get_progress")
def get_progress():
    if "email" not in session:
        return {"error": "Not logged in"}, 401

    user = users_col.find_one({"email": session["email"]})

    history = list(game_history_col.find(
        {"user_id": user["_id"]}
    ).sort("played_at", 1))

    progress = {}

    for h in history:
        g = h["game_name"]
        progress.setdefault(g, {
            "scores": [],
            "dates": [],
            "total_games": 0,
            "best_score": 0,
            "average_score": 0
        })

        progress[g]["scores"].append(h["score"])
        progress[g]["dates"].append(h["played_at"].strftime("%m/%d"))
        progress[g]["total_games"] += 1
        progress[g]["best_score"] = max(progress[g]["best_score"], h["score"])

    for g in progress:
        s = progress[g]["scores"]
        progress[g]["average_score"] = sum(s) / len(s)

    return {"progress": progress}, 200


# ------------------ STATIC PAGES ------------------
@app.route("/progress")
def progress_page():
    return render_template("progress.html")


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
