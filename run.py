"""
RetinaGrid — dev server entry point.

    pip install -r requirements.txt
    cp .env.example .env      # then edit .env — never commit it
    python run.py

Then open http://127.0.0.1:5000
"""

import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=app.config.get("DEBUG", False),
    )
