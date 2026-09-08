"""Natural phrasing mapped to explicit actions, with payloads kept intact."""
import re


def media_request(text):
    """Return (action, query), an empty query for a follow-up, or None."""
    text = text.strip().rstrip(".!?").strip()
    text = re.sub(r"\s+(?:for me|please)$", "", text, flags=re.I).strip()
    combined = re.fullmatch(r"open\s+you\s*tube\s+and\s+play\s+(.+)", text, re.I)
    if combined:
        text = "play " + combined[1] + " on YouTube"
    match = re.fullmatch(
        r"(?:(?:i (?:want|would like)(?: you)? to |i'd like to )?)"
        r"(?:play|put on|listen to|hear)\b\s*(.*)", text, re.I)
    if match:
        query = re.sub(r"^me\s+", "", match[1].strip(), flags=re.I)
        platform = re.search(r"\s+(?:on|from|using|in)\s+(you\s*tube|spotify)$", query, re.I)
        action = "spotify_play_song" if platform and platform[1].casefold() == "spotify" else "play_on_youtube"
        if platform:
            query = query[:platform.start()].strip()
        query = re.sub(r"^(?:me\s+)?(?:(?:a|the)\s+)?(?:song|track|video|music)[,:]?\s+(?:(?:called|named)\s+)?",
                       "", query, flags=re.I).strip()
        if re.fullmatch(r"(?:me\s+)?(?:(?:a|some|the)\s+)?(?:song|music|video|track)|(?:on\s+)?you\s*tube", query, re.I):
            query = ""
        return action, query
    match = re.fullmatch(r"(?:search(?: for)?|find|look(?: up| for))\s+(.+?)\s+(?:on|in)\s+you\s*tube", text, re.I)
    if not match:
        match = re.fullmatch(r"(?:search|find)(?: on)?\s+you\s*tube\s+(?:for\s+)?(.+)", text, re.I)
    if match:
        return "search_youtube", match[1].strip()
    return None


def desktop_request(text):
    key = text.casefold().rstrip(".!?").strip()
    patterns = (
        (r"(?:close|shut)(?: down)? (?:the |this |that |my )?(?:current |active )?(?:browser )?tab", "close_tab"),
        (r"(?:close|shut)(?: down)? (?:the |this |that |my )?(?:current |active )?window", "close_window"),
        (r"(?:open|create) (?:a |the )?(?:new |browser )?tab", "new_tab"),
        (r"(?:reopen|restore|bring back) (?:the |my )?(?:last |closed )?tab", "reopen_tab"),
        (r"(?:refresh|reload) (?:the |this )?(?:page|tab|website)", "refresh_page"),
        (r"(?:turn|put) (?:the )?(?:sound|volume) up|make (?:it|the music) louder", "increase_volume"),
        (r"(?:turn|put) (?:the )?(?:sound|volume) down|make (?:it|the music) quieter", "decrease_volume"),
        (r"(?:pause|resume) (?:the |this )?(?:song|video|music|playback)", "media_play_pause"),
        (r"(?:skip|play|go to) (?:the )?next (?:song|track)", "media_next"),
    )
    for pattern, action in patterns:
        if re.fullmatch(pattern, key):
            return action, ()
    match = re.fullmatch(r"(?:open|launch|start(?: up)?|bring up)\s+(?:the\s+)?(.+?)(?:\s+for me)?", text, re.I)
    if match:
        app = re.sub(r"\s+(?:app|application|browser)$", "", match[1], flags=re.I).strip()
        # Folder and other specialized commands are handled by the main router.
        if re.match(r"(?:(?:my|a|the)\s+)?(?:folder|file|new|task|reminder|timer|alarm|focus)\b", app, re.I):
            return None
        return "open_application", (app,)
    return None
