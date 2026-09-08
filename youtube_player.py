"""Resolve a public YouTube search to a watch page, without downloading media."""
import logging
import re
import webbrowser
from urllib.parse import urlencode

logger = logging.getLogger(__name__)


def play(query):
    query = query.strip()
    if not query:
        raise ValueError("Tell me the song or video name.")
    try:
        from yt_dlp import YoutubeDL
        options = {
            "quiet": True, "no_warnings": True, "logger": logger,
            "extract_flat": True, "skip_download": True, "noplaylist": True,
            "playlistend": 1, "socket_timeout": 8, "retries": 0,
            "extractor_retries": 0, "cachedir": False,
        }
        with YoutubeDL(options) as youtube:
            result = youtube.extract_info("ytsearch1:" + query, download=False)
        entry = next((row for row in (result or {}).get("entries", []) if row), None)
        video_id = (entry or {}).get("id", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            raise ValueError("No playable result returned")
    except Exception:
        logger.warning("YouTube lookup unavailable; opening search results", exc_info=True)
        url = "https://www.youtube.com/results?" + urlencode({"search_query": query})
        if not webbrowser.open(url):
            return "Could not open YouTube. Check your default browser."
        return f"YouTube could not select a video automatically. Opened results for {query}."
    url = "https://www.youtube.com/watch?" + urlencode({"v": video_id, "autoplay": 1})
    if not webbrowser.open(url):
        return "Found a video, but could not open your browser."
    title = " ".join(str(entry.get("title") or query).split())[:160]
    return f"Opening {title} on YouTube. If playback is blocked, press Play in the browser."
