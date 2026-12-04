"""Serverless entrypoint (alternative to Render): exposes the Django WSGI app."""

from config.wsgi import application

app = application
