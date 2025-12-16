"""
Interview Agent Frontend Launcher
Starts the API server and opens the browser to the frontend application.
"""

import os
import sys
import time
import webbrowser
import threading
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Load environment
from dotenv import load_dotenv
load_dotenv()


def open_browser(url: str, delay: float = 2.0):
    """Open browser after a delay to let server start."""
    time.sleep(delay)
    print(f"\n[BROWSER] Opening {url}")
    webbrowser.open(url)


def main():
    print("=" * 60)
    print("  INTERVIEW AGENT - Frontend Prototype")
    print("=" * 60)
    print()
    print("Starting server...")
    print()
    print("  Frontend URL: http://localhost:8000/app")
    print("  API Docs:     http://localhost:8000/docs")
    print("  Health Check: http://localhost:8000/health")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 60)

    # Start browser in background thread
    browser_thread = threading.Thread(
        target=open_browser,
        args=("http://localhost:8000/app",),
        daemon=True
    )
    browser_thread.start()

    # Start the server
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
        log_level="info"
    )


if __name__ == "__main__":
    main()
