"""Optional text-only AI. Responses never execute desktop commands."""
import requests


def ask_local(prompt: str, model: str) -> str:
    if not model.strip():
        return ("To use AI questions, run Ollama locally, install a model of your choice, and enter "
                "its name in Settings. Built-in desktop commands are ready now.")
    try:
        # Ignore proxy environment variables: prompts go to this machine's server.
        with requests.Session() as session:
            session.trust_env = False
            response = session.post("http://127.0.0.1:11434/api/chat", json={
                "model": model.strip(), "stream": False,
                "messages": [
                    {"role": "system", "content": "You are JARVIS, a helpful desktop assistant. Answer concisely. "
                     "You cannot execute actions or access the user's files. Never claim you did."},
                    {"role": "user", "content": prompt}],
                "options": {"num_predict": 512}}, timeout=(3, 45))
        if response.status_code == 404:
            return "That model is not available in Ollama. Check its exact installed name in Settings."
        response.raise_for_status()
        answer = response.json().get("message", {}).get("content", "").strip()
        return answer or "The model returned an empty answer. Try another prompt."
    except requests.ConnectionError:
        return "Ollama is not running on this computer. Start it and try again."
    except requests.Timeout:
        return "The local AI took too long to respond. Try again with a shorter question."
    except (requests.RequestException, ValueError, AttributeError):
        return "The local AI request failed. Check that your Ollama model is ready."
