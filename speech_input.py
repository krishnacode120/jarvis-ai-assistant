"""Signal quality and conservative wake-phrase matching for local recognition."""
import math


def audio_quality(samples):
    if not samples:
        return 0.0, "No input"
    peak = max(abs(sample) for sample in samples)
    rms = math.sqrt(sum(sample * sample for sample in samples) / len(samples)) / 32768
    db = 20 * math.log10(max(rms, 0.000001))
    if peak >= 32000:
        return min(1.0, peak / 32768), "Too loud / lower microphone boost"
    if db < -50:
        return min(1.0, rms * 8), "Quiet / move closer if speaking"
    return min(1.0, rms * 8), "Input detected"


def wake_end(results):
    """Find a confident wake phrase at the start; never trust partial guesses."""
    words = [word for result in results for word in result.get("result", [])]
    if not words:
        return None
    first = words[0].get("word", "")
    count = 2 if first in ("hey", "hello", "okay", "ok", "hi") else 1
    prefix = words[:count]
    if len(prefix) != count or prefix[-1].get("word") != "jarvis":
        return None
    # An unknown word before the name or an implausible duration is background speech.
    duration = float(prefix[-1]["end"]) - float(prefix[0]["start"])
    if not 0.12 <= duration <= 2.5:
        return None
    if any(float(word.get("conf", 0)) < 0.85 for word in prefix):
        return None
    return float(prefix[-1]["end"])


def after_wake(result, endpoint):
    """Use word timestamps so a misheard name doesn't remove command words."""
    words = result.get("result", [])
    return " ".join(word["word"] for word in words
                    if (float(word["start"]) + float(word["end"])) / 2 > endpoint)


def confidence(result):
    words = result.get("result", [])
    if not words:
        return None
    return sum(float(word.get("conf", 0)) for word in words) / len(words)
