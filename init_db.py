# init_db.py
import sqlite3

connection = sqlite3.connect("echovault.db")
cursor = connection.cursor()

# WHY: We use "DROP TABLE IF EXISTS" to ensure we start with a clean slate
# every time we run this script. This is perfect for development but you would
# use a more advanced "migration" tool in production.
cursor.execute("DROP TABLE IF EXISTS tracks")
cursor.execute("DROP TABLE IF EXISTS play_events")

# --- Create the 'tracks' table (slightly updated from Day 1) ---
# Note: I've renamed file_url to filepath for clarity as per the syllabus.
cursor.execute(
    """
    CREATE TABLE tracks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        artist TEXT NOT NULL,
        duration_seconds INTEGER NOT NULL,
        filepath TEXT NOT NULL
    )
"""
)

# --- Create the 'play_events' table ---
# This is our new table for tracking plays.
cursor.execute(
    """
    CREATE TABLE play_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        track_id INTEGER NOT NULL,
        played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
        FOREIGN KEY (track_id) REFERENCES tracks (id)
    )
"""
)

# EXPLANATION of the new 'play_events' table:
# - id: A unique ID for this specific play event.
# - track_id: This is the FOREIGN KEY. It will store the ID of the track that was played.
# - played_at: A timestamp for when the play occurred.
#   - TIMESTAMP: A data type for storing date and time.
#   - DEFAULT CURRENT_TIMESTAMP: A powerful SQL feature. If we don't provide a value
#     for this column when we insert a row, the database will automatically fill it
#     with the current date and time.
# - FOREIGN KEY (track_id) REFERENCES tracks (id): This is the formal declaration
#   of the link. It tells the database: "The value in this table's 'track_id' column
#   MUST match a value that already exists in the 'tracks' table's 'id' column."
#   This enforces data integrity, preventing "orphan" play events.

connection.commit()
connection.close()

print("Database rebuilt with 'tracks' and 'play_events' tables.")
