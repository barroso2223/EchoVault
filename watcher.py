import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from sync_db import sync_music_library


class MusicHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith(".mp3"):
            print(f"New file detected: {event.src_path}. Syncing...")
            sync_music_library()


if __name__ == "__main__":
    event_handler = MusicHandler()
    observer = Observer()
    observer.schedule(event_handler, path="static/audio", recursive=False)
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
