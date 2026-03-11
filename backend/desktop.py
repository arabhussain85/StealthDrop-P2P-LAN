"""StealthDrop — Desktop Wrapper using PyWebview."""

import os
import sys
import time
import threading
import uvicorn
import webview
from config import settings
from main import app, find_available_port


class NativeAPI:
    """Exposes native OS functionalities to the React frontend."""
    
    def __init__(self, window):
        self.window = window

    def select_files(self):
        """Open native file dialog and return local absolute paths."""
        try:
            files = self.window.create_file_dialog(
                webview.OPEN_DIALOG, 
                allow_multiple=True
            )
            return list(files) if files else []
        except Exception as e:
            return []

    def select_folder(self):
        """Open native folder dialog and return local absolute path."""
        try:
            folders = self.window.create_file_dialog(
                webview.FOLDER_DIALOG
            )
            return list(folders) if folders else []
        except Exception as e:
            return []


def start_fastapi():
    """Start the FastAPI server in a background thread."""
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=settings.api_port,
        reload=False,
        log_level="warning",
    )


def main():
    """Main entry point for PyWebview Desktop App."""
    # Find available port to prevent collision
    settings.api_port = find_available_port(settings.api_port)
    os.environ["API_PORT"] = str(settings.api_port)

    # Start FastAPI in background
    api_thread = threading.Thread(target=start_fastapi, daemon=True)
    api_thread.start()

    # Wait for server to start
    url = f"http://127.0.0.1:{settings.api_port}"
    time.sleep(1.5)  # Give uvicorn a moment to bind

    # Create PyWebview window
    window = webview.create_window(
        title="StealthDrop",
        url=url,
        width=1000,
        height=700,
        min_size=(800, 600),
        background_color="#0F172A", # Tailwind slate-900 (Dark theme background)
    )

    # Attach Native API
    window.expose(NativeAPI(window).select_files)
    window.expose(NativeAPI(window).select_folder)

    # Start webview loop
    webview.start(private_mode=False)


if __name__ == "__main__":
    main()
