# sync_db.py
import os
import sqlite3
from tinytag import TinyTag

# Define the path to our audio library
AUDIO_DIR = os.path.join("static", "audio")


def sync_music_library():
    """
    Scans the audio directory, compares it to the database,
    and adds any new tracks found.
    """
    print("Starting music library synchronization...")

    # --- Step 1: Get the list of audio files on disk ---
    # os.path.join ensures the path works on any OS (Windows, Mac, Linux).
    # We create a set for efficient lookups later.
    disk_files = {f for f in os.listdir(AUDIO_DIR) if f.endswith(".mp3")}
    print(f"Found {len(disk_files)} MP3 files on disk.")

    # --- Step 2: Get the list of filepaths already in the database ---
    conn = sqlite3.connect("echovault.db")
    cursor = conn.cursor()

    # We only select the 'filepath' column. The result is a list of tuples.
    cursor.execute("SELECT filepath FROM tracks")
    # We use a set comprehension to flatten the list and extract just the filename.
    # os.path.basename gets 'song.mp3' from '/static/audio/song.mp3'
    db_files = {os.path.basename(row[0]) for row in cursor.fetchall()}
    print(f"Found {len(db_files)} tracks in the database.")

    # --- Step 3: Find the files that are on disk but NOT in the database ---
    new_files = disk_files - db_files
    if not new_files:
        print("Database is already up-to-date. Nothing to do.")
        conn.close()
        return

    print(f"Found {len(new_files)} new tracks to add.")

    # --- Step 4: Process and add each new file ---
    for filename in new_files:
        filepath_full = os.path.join(AUDIO_DIR, filename)
        # The URL path the browser will use
        filepath_for_db = f"/static/audio/{filename}"

        try:
            # HOW: Use TinyTag to read the MP3 file's metadata
            tag = TinyTag.get(filepath_full)

            # --- Defensive Coding: Handle missing metadata tags ---
            # WHAT: If a tag doesn't exist, tag.title will be None. We provide a
            # fallback value. For title, we clean up the filename.
            title = tag.title or os.path.splitext(filename)[0].replace("_", " ").title()
            artist = tag.artist or "Unknown Artist"
            # Duration is in seconds, round it to an integer.
            duration = int(tag.duration) if tag.duration else 0

            print(f"  -> Adding '{title}' by '{artist}' ({duration}s)")

            # Use a parameterized query to insert the new track safely
            cursor.execute(
                "INSERT INTO tracks (title, artist, duration_seconds, filepath) VALUES (?, ?, ?, ?)",
                (title, artist, duration, filepath_for_db),
            )

        except Exception as e:
            print(f"  -> ERROR: Could not process file '{filename}'. Reason: {e}")

    conn.commit()
    conn.close()
    print("Synchronization complete!")


# This makes the script runnable from the command line
if __name__ == "__main__":
    sync_music_library()
