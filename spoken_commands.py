"""Convert command arguments from speech without rewriting saved text."""
import re

VALUES = {word: value for value, word in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
VALUES.update(dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10))))
ATOM = r"(?:" + "|".join(VALUES) + r"|hundred|thousand)"
NUMBER = re.compile(r"\b" + ATOM + r"(?:[ -]+(?:and[ -]+)?" + ATOM + r")*\b", re.I)


def _number(match):
    total = group = 0
    for word in re.findall(r"[a-z]+", match[0].lower()):
        if word == "hundred":
            group = max(1, group) * 100
        elif word == "thousand":
            total += max(1, group) * 1000
            group = 0
        elif word != "and":
            group += VALUES[word]
    return str(total + group)


def _numbers(text):
    return NUMBER.sub(_number, text)


def _alarm_time(text):
    text = re.sub(r"\b([ap])\s+m\b", r"\1m", text, flags=re.I)
    period = re.search(r"\s*(am|pm)$", text, re.I)
    suffix = " " + period[1].lower() if period else ""
    clock = text[:period.start()].strip() if period else text.strip()
    hours = r"(?:twenty(?:[ -](?:one|two|three))?|" + "|".join(
        word for word, value in VALUES.items() if value < 20) + r"|\d{1,2})"
    match = re.fullmatch(r"(" + hours + r")(?:[ :]+(.+))?", clock, re.I)
    if not match:
        return text
    hour = _numbers(match[1])
    minute = _numbers(re.sub(r"^o(?:h)?\s+", "zero ", match[2] or "0", flags=re.I))
    if not hour.isdigit() or not minute.isdigit():
        return text
    return f"{int(hour)}:{int(minute):02d}{suffix}"


def normalize_spoken_command(text):
    text = text.strip()
    # Named timer labels and search queries remain the user's original text.
    named_timer = re.fullmatch(
        r"((?:set (?:a )?)?(?:timer|countdown)(?: for)?\s+)(.+?)(\s+(?:called|named)\s+)(.+)", text, re.I)
    if named_timer:
        return named_timer[1] + _numbers(named_timer[2]) + named_timer[3] + named_timer[4]
    # Reminder labels are user content; normalize only the duration.
    reminder = re.fullmatch(r"(remind me in\s+)(.+?)(\s+to\s+)(.+)", text, re.I)
    if reminder:
        return reminder[1] + _numbers(reminder[2]) + reminder[3] + reminder[4]
    alarm = re.fullmatch(r"((?:(?:set (?:an? )?)?alarm (?:for|at)|wake me (?:up )?at)\s+)(.+)", text, re.I)
    if alarm:
        return alarm[1] + _alarm_time(alarm[2])
    # Keep the range separator 'and' out of the number parser.
    random_range = re.fullmatch(r"((?:give me a )?random number between\s+)(.+?)(\s+and\s+)(.+)", text, re.I)
    if random_range:
        return random_range[1] + _numbers(random_range[2]) + random_range[3] + _numbers(random_range[4])
    for pattern in (
        r"((?:set (?:a )?)?(?:timer|countdown)(?: for)?\s+)(.+)",
        r"((?:complete|finish|done) task\s+)(.+)",
        r"(cancel (?:timer|reminder|alarm)\s+)(.+)",
        r"(snooze\s+)(.+)",
        r"((?:calculate|compute|convert|evaluate|what is|what's|how much is)\s+)(.+)",
        r"(roll\s+)(.+)",
    ):
        match = re.fullmatch(pattern, text, re.I)
        if match:
            return match[1] + _numbers(match[2])
    timer = re.fullmatch(r"(.+?)(\s+timer)", text, re.I)
    if timer and re.match(r"(?:\d+(?:\.\d+)?|" + ATOM + r")\b", timer[1], re.I):
        return _numbers(timer[1]) + timer[2]
    replacements = {"open note pad": "open notepad", "open you tube": "open youtube",
                    "open get hub": "open github", "confirm action": "confirm"}
    return replacements.get(text.lower(), text)
