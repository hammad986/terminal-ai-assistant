"""
api/state.py

Module-level state shared across the API package.

Storing APP_START_TIME here (instead of in app.py) prevents
a circular import between api/app.py and api/routes/health.py.
"""

from datetime import datetime

# Set once when the API server process starts.
APP_START_TIME: datetime = datetime.now()
