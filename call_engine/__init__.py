"""
SinTam call translation library.

Install::

    pip install -e .

Use as a library::

    from call_engine import create_app, serve

    app = create_app(
        gemini_api_key="...",
        call_engine_token="shared-secret",
    )
    # mount app in your own FastAPI/Starlette stack, or:
    serve(host="0.0.0.0", port=8000, gemini_api_key="...", call_engine_token="...")

Or run the bundled ASGI app::

    uvicorn call_engine:app --host 127.0.0.1 --port 8000 --ws-max-size 6401
"""

from call_engine.app import app, create_app, serve

__version__ = "1.0.0"
__all__ = [
    "app",
    "create_app",
    "serve",
    "__version__",
]
