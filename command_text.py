"""Shared command cleanup; dictated content keeps its spelling and punctuation."""
import re

WAKE = re.compile(r"^(?:(?:hey|hello|hi|okay|ok)[\s,.:!?]+)?(?:jarvis|jar viss|jar vice)\b[\s,:.!?]*", re.I)
POLITE = re.compile(r"^(?:please\s+|(?:can|could|would|will) you (?:please )?|i (?:want|need|would like) you to |i'd like you to )", re.I)
PAYLOAD = re.compile(
    r"^(?:take a note|note down|remember that|write a note|jot this down|write in notes|"
    r"add to notes|note this down|write this down|dictate to notes|save to notes|"
    r"add task|new task|todo|add todo|remind me|search|youtube search|google|wikipedia|wiki|"
    r"tell me about|ask|type|copy to clipboard|write in|write to|add to|dictate to|"
    r"send email|send whatsapp|play|translate|find on maps|directions to|navigate to|"
    r"where is|location of|create|make|new file|delete|remove|erase|rename|move|"
    r"open (?:my )?folder|go to|visit)\b", re.I,
)


def prepare_command(text):
    text = text.strip().replace("’", "'")
    text = WAKE.sub("", text, count=1)
    for _ in range(2):
        text = POLITE.sub("", text, count=1).strip()
    if not PAYLOAD.match(text):
        text = re.sub(r"(?:\s+please)?[.!?]*$", "", text, flags=re.I).strip()
    return text or "hello"
