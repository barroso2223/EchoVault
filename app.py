# app.py
import logging
from logging.handlers import RotatingFileHandler  # Import the file handler
import os  # We'll need this for environment variables later
from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
import sqlite3
from sync_db import sync_music_library

# Run sync immediately when the script starts
sync_music_library()

app = Flask(__name__)
CORS(app)

# --- CORRECTED & FINAL LOGGING SETUP ---
if not app.debug:
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    file_handler = RotatingFileHandler(
        "echovault.log", maxBytes=1024 * 1024, backupCount=3
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    # Add the handler directly to the app's specific logger
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.info("EchoVault application startup")


# Helper function to get a database connection.
# This helps avoid repeating the same code. It also returns a "row factory"
# connection that returns rows as dictionary-like objects, which is easier
# to convert to JSON.
def get_db_connection():
    conn = sqlite3.connect("echovault.db")
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    return render_template("index.html")


# ---- Endpoint 1: Health Check ----
# WHAT: A simple endpoint to confirm the service is running.
# WHERE: Used by monitoring services (like AWS CloudWatch, Datadog) to check
# if the application is alive and healthy.
@app.route("/health", methods=["GET"])
def health_check():
    app.logger.info("Health check endpoint was reached.")
    return jsonify({"status": "ok"})


# ---- Endpoint 2: Get All Tracks ----
# WHAT: Retrieves a list of all tracks from the database.
@app.route("/tracks", methods=["GET"])
def get_tracks():
    app.logger.info("Fetching all tracks.")
    conn = get_db_connection()
    tracks = conn.execute("SELECT * FROM tracks").fetchall()
    conn.close()
    # Convert the list of Row objects to a list of dictionaries
    return jsonify([dict(track) for track in tracks])


# ---- Endpoint 3: Create a New Track ----
# WHAT: Adds a new track to the database. It expects JSON data in the request body.
@app.route("/tracks", methods=["POST"])
def add_track():
    # HOW: request.get_json() parses the incoming request body as JSON.
    new_track = request.get_json()
    app.logger.info(f"Attempting to add new track: {new_track['title']}")

    # --- SECURITY: Input Validation ---
    # WHY: NEVER trust data from a client. Always validate. Is the data there?
    # Does it have the fields we need?
    if not new_track or "title" not in new_track or "artist" not in new_track:
        app.logger.warning("Track creation failed due to missing data.")
        return (
            jsonify({"error": "Missing required track data"}),
            400,
        )  # 400 = Bad Request

    title = new_track["title"]
    artist = new_track["artist"]
    filepath = new_track.get(
        "filepath", "default/path/to/audio.mp3"
    )  # Use .get for optional fields
    duration_seconds = new_track.get("duration_seconds", 0)

    conn = get_db_connection()
    cursor = conn.cursor()

    # --- SECURITY: Parameterized Queries ---
    # WHY: NEVER format SQL strings like f"INSERT ... VALUES ('{title}', ...)"
    # This is how SQL Injection happens. An attacker could provide a title like
    # "My Song'); DROP TABLE tracks;--" and delete your database.
    # HOW: The '?' placeholders are safely filled in by the database driver,
    # treating all input as simple data, not as commands to be executed.
    cursor.execute(
        "INSERT INTO tracks (title, artist, filepath, duration_seconds) VALUES (?, ?, ?, ?)",
        (title, artist, filepath, duration_seconds),
    )

    track_id = cursor.lastrowid  # Get the ID of the new track
    conn.commit()
    conn.close()

    app.logger.info(f"Successfully created track '{title}' with ID: {track_id}")
    return (
        jsonify({"id": track_id, "title": title, "artist": artist}),
        201,
    )  # 201 = Created


# ---- Endpoint 4: Log a Play Event for a Track ----
# WHAT: Creates a record that a specific track was played.
# Notice the URL: <int:track_id>. This is a "path converter".
# Flask will capture the number from the URL and pass it as an argument
# to our function, already converted to an integer.
# Example URL: /tracks/1/play
@app.route("/tracks/<int:track_id>/play", methods=["POST"])
def log_play_event(track_id):
    conn = get_db_connection()

    # --- SECURITY/VALIDATION: Does this track even exist? ---
    # Before we log a play, we should check that the track_id is valid.
    track = conn.execute("SELECT * FROM tracks WHERE id = ?", (track_id,)).fetchone()

    if track is None:
        app.logger.warning(
            f"Attempted to log play for non-existent track ID: {track_id}"
        )
        # WHERE: If a resource is not found, we should return a 404 error.
        return jsonify({"error": "Track not found"}), 404

    # HOW: We insert into the new table. We only need to provide the track_id.
    # The 'id' is auto-incremented and 'played_at' uses the default current timestamp.
    conn.execute("INSERT INTO play_events (track_id) VALUES (?)", (track_id,))
    conn.commit()
    conn.close()

    app.logger.info(f"Logged play event for track ID: {track_id}")
    return jsonify({"message": f"Play event logged for track {track_id}"}), 201


# ---- Endpoint 5: Get All Play Events for a Track ----
# WHAT: Retrieves the play history for one specific track.
@app.route("/tracks/<int:track_id>/plays", methods=["GET"])
def get_play_events(track_id):
    conn = get_db_connection()
    # First, check if the track exists, same as above.
    track = conn.execute("SELECT * FROM tracks WHERE id = ?", (track_id,)).fetchone()
    if track is None:
        return jsonify({"error": "Track not found"}), 404

    # --- SQL FILTERING: The WHERE clause ---
    # This is the core of filtering. We are selecting all columns (*) from
    # play_events WHERE the track_id column matches the ID we got from the URL.
    events = conn.execute(
        "SELECT * FROM play_events WHERE track_id = ?", (track_id,)
    ).fetchall()
    conn.close()

    app.logger.info(f"Fetched {len(events)} play events for track ID: {track_id}")
    return jsonify([dict(event) for event in events])


if __name__ == "__main__":
    # debug=False for this run, so we can see our own logging format.
    app.run(debug=False, port=5001)
