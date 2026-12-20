"""One-command launcher: initialise DB, seed demo data if empty, start API (port 8000) + Streamlit (port 8501).

    python run_app.py
Stop with Ctrl+C.
"""
import os
import subprocess
import sys
import time
import urllib.request

from app.db.database import connect, init_db
from app.db.seed import seed_demo

API_PORT = os.environ.get("PLANNER_API_PORT", "8000")


def main() -> None:
    init_db()
    conn = connect()
    try:
        if not conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            print("Seeding demo data ...", seed_demo(conn))
    finally:
        conn.close()
    env = dict(os.environ, PLANNER_API_URL=f"http://127.0.0.1:{API_PORT}")
    api = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.api.main:app", "--port", API_PORT], env=env)
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{API_PORT}/health", timeout=1)
                break
            except Exception:
                time.sleep(0.5)
        print("\nDemo logins: student1 / Student1234 | student2 / Student5678 | admin / Admin12345\n")
        subprocess.run([sys.executable, "-m", "streamlit", "run", "ui/app.py"], env=env)
    finally:
        api.terminate()


if __name__ == "__main__":
    main()
