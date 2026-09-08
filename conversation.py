"""Short replies to an active question; never authorize from a substring."""
import re

CONFIRM_SECONDS = 10
YES = frozenset({"yes", "yeah", "yep", "yes please", "yes confirm", "yes do it",
                 "yes go ahead", "yes confirm please", "confirm please", "yes close it", "yes close the tab", "confirm", "confirm action", "go ahead", "do it"})
NO = frozenset({"no", "nope", "no thanks", "no thank you", "no cancel", "no don't",
                "don't", "don't do it", "do not", "do not do it", "cancel", "cancel action",
                "never mind", "nevermind"})


def answer(text):
    key = re.sub(r"[,;:.!?]+", " ", text.casefold().replace("’", "'"))
    key = " ".join(key.strip(" .!?").split())
    return True if key in YES else False if key in NO else None
