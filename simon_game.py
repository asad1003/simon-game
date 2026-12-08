import json
import os
import random
from pathlib import Path

from flask import Flask, jsonify, render_template, session


app = Flask(__name__)
app.secret_key = os.environ.get("SIMON_SECRET_KEY") or os.urandom(32)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

SCORE_FILE = Path(__file__).with_name("higherscore.json")
COLORS = ("red", "green", "blue", "yellow")


def load_scores():
    try:
        with SCORE_FILE.open(encoding="utf-8") as score_file:
            scores = json.load(score_file)
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        return []

    if not isinstance(scores, list):
        return []
    return [score for score in scores if isinstance(score, int) and not isinstance(score, bool)]


def save_scores(scores):
    with SCORE_FILE.open("w", encoding="utf-8") as score_file:
        json.dump(scores, score_file, indent=4)


def add_score(new_score):
    scores = load_scores()
    scores.append(new_score)
    scores.sort(reverse=True)
    save_scores(scores)


def get_high_score():
    return max(load_scores(), default=0)


def get_game():
    return session.get(
        "game",
        {"sequence": [], "player_sequence": [], "score": 0, "playing": False, "accepting_input": False},
    )


def game_payload(game):
    return {
        "score": game["score"],
        "round": len(game["sequence"]),
        "high_score": max(get_high_score(), game["score"]),
        "playing": game["playing"],
        "accepting_input": game["accepting_input"],
    }


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/state")
def state():
    return jsonify(game_payload(get_game()))


@app.post("/api/start")
def start_game():
    game = {
        "sequence": [random.choice(COLORS)],
        "player_sequence": [],
        "score": 0,
        "playing": True,
        "accepting_input": False,
    }
    session["game"] = game
    return jsonify({**game_payload(game), "sequence": game["sequence"], "message": "Watch the sequence"})


@app.post("/api/ready")
def ready_for_input():
    game = get_game()
    if game["playing"]:
        game["accepting_input"] = True
        session["game"] = game
    return jsonify(game_payload(game))


@app.post("/api/guess/<color>")
def guess(color):
    game = get_game()
    if color not in COLORS:
        return jsonify({"error": "Unknown color"}), 400
    if not game["playing"] or not game["accepting_input"]:
        return jsonify({"error": "The game is not accepting input"}), 409

    position = len(game["player_sequence"])
    if game["sequence"][position] != color:
        game["playing"] = False
        game["accepting_input"] = False
        add_score(game["score"])
        session["game"] = game
        return jsonify({**game_payload(game), "game_over": True, "message": "Sequence missed"})

    game["player_sequence"].append(color)
    if len(game["player_sequence"]) == len(game["sequence"]):
        game["score"] += 1
        game["player_sequence"] = []
        game["accepting_input"] = False
        game["sequence"].append(random.choice(COLORS))
        session["game"] = game
        return jsonify(
            {
                **game_payload(game),
                "correct": True,
                "round_complete": True,
                "sequence": game["sequence"],
                "message": "Correct!",
            }
        )

    session["game"] = game
    return jsonify({**game_payload(game), "correct": True, "round_complete": False})


@app.get("/api/scores")
def scores():
    all_scores = sorted(load_scores(), reverse=True)
    return jsonify({"scores": all_scores[:20], "high_score": max(all_scores, default=0)})


@app.post("/api/scores/clear")
def clear_scores():
    save_scores([])
    return jsonify({"scores": [], "high_score": 0})


@app.post("/api/reset")
def reset_game():
    session.pop("game", None)
    return jsonify(game_payload(get_game()))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)