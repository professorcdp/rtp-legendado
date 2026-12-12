"""Runs before any test: the whole suite is offline and has no translation key."""
import os

os.environ["RTP_OFFLINE"] = "1"
os.environ.pop("ANTHROPIC_API_KEY", None)
