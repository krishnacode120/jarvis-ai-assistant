"""Install the local recognition model and neural voice into JARVIS's data folder."""
import argparse
import json
import re
from pathlib import Path
import shutil
import tempfile
import urllib.request
import zipfile

from app_state import data_directory

DEFAULT_PROFILE = "en-in"
RECOGNITION_PROFILES = {
    "en-us": ("English / enhanced", "vosk-model-en-us-0.22-lgraph"),
    "en-in": ("Indian English", "vosk-model-small-en-in-0.4"),
    "en-us-light": ("English / lightweight", "vosk-model-small-en-us-0.15"),
}
ASR_NAME = RECOGNITION_PROFILES[DEFAULT_PROFILE][1]
VOICE_NAME = "en_GB-alan-medium"
ASR_URL = f"https://alphacephei.com/vosk/models/{ASR_NAME}.zip"
VOICE_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/"
RECOGNITION_FILES = ("am/final.mdl", "conf/mfcc.conf", "conf/model.conf",
                     "graph/Gr.fst", "graph/HCLr.fst")



def model_directory():
    return data_directory() / "models"


def recognition_path(profile=DEFAULT_PROFILE):
    return model_directory() / RECOGNITION_PROFILES[profile][1]


def voice_path():
    return model_directory() / (VOICE_NAME + ".onnx")


def recognition_ready(directory=None, profile=DEFAULT_PROFILE):
    directory = Path(directory) if directory is not None else recognition_path(profile)
    try:
        return all((directory / name).is_file() and (directory / name).stat().st_size > 0
                   for name in RECOGNITION_FILES)
    except OSError:
        return False


def voice_ready():
    try:
        config = json.loads(voice_path().with_suffix(".onnx.json").read_text(encoding="utf-8"))
        return (voice_path().is_file() and voice_path().stat().st_size > 0
                and isinstance(config, dict) and isinstance(config.get("audio"), dict)
                and isinstance(config["audio"].get("sample_rate"), int)
                and config["audio"]["sample_rate"] > 0 and bool(config.get("phoneme_id_map")))
    except (OSError, ValueError, TypeError):
        return False


COMMAND_MODEL_FILES = ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt")
COMMAND_MODEL_REVISION = "536b0662742c02347bc0e980a01041f333bce120"
COMMAND_MODEL_URL = f"https://huggingface.co/Systran/faster-whisper-small/resolve/{COMMAND_MODEL_REVISION}/"


def command_model_path():
    return model_directory() / "faster-whisper-small"


def command_model_ready():
    try:
        return all((command_model_path() / name).is_file()
                   and (command_model_path() / name).stat().st_size > 0
                   for name in COMMAND_MODEL_FILES)
    except OSError:
        return False


def install_command_model(force=False):
    for name in COMMAND_MODEL_FILES:
        target = command_model_path() / name
        if force or not target.is_file() or target.stat().st_size == 0:
            download(COMMAND_MODEL_URL + name, target)
    print("Installed local Whisper command transcription model.", flush=True)


def assets_ready(profile=DEFAULT_PROFILE):
    return recognition_ready(profile=profile) and voice_ready() and command_model_ready()


def download(url, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    pending = destination.with_name(destination.name + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "JarvisDesktop/3.0"})
    print(f"Downloading {destination.name}...", flush=True)
    try:
        with urllib.request.urlopen(request, timeout=60) as response, pending.open("wb") as output:
            expected = response.headers.get("Content-Length")
            shutil.copyfileobj(response, output, 1024 * 1024)
        size = pending.stat().st_size
        if size == 0 or (expected is not None and size != int(expected)):
            raise OSError(f"Incomplete download of {destination.name}; run repair again.")
        pending.replace(destination)
    finally:
        pending.unlink(missing_ok=True)


def install_recognition(profile=DEFAULT_PROFILE, force=False):
    models = model_directory()
    models.mkdir(parents=True, exist_ok=True)
    name = RECOGNITION_PROFILES[profile][1]
    destination = recognition_path(profile)
    if force or not recognition_ready(profile=profile):
        with tempfile.TemporaryDirectory(prefix="jarvis-download-", dir=models) as temporary:
            directory = Path(temporary).resolve()
            archive = directory / "recognition.zip"
            download(f"https://alphacephei.com/vosk/models/{name}.zip", archive)
            with zipfile.ZipFile(archive) as bundle:
                for entry in bundle.infolist():
                    candidate = (directory / entry.filename).resolve()
                    if not candidate.is_relative_to(directory):
                        raise ValueError("Unexpected path in recognition model archive")
                bundle.extractall(directory)
            extracted = directory / name
            if not recognition_ready(extracted):
                raise ValueError("The downloaded recognition model is incomplete.")
            if destination.exists():
                shutil.copytree(extracted, destination, dirs_exist_ok=True)
            else:
                extracted.rename(destination)
    # Allow a natural pause before deciding that a command is finished.
    config_path = destination / "conf" / "model.conf"
    config = config_path.read_text(encoding="utf-8")
    for rule, delay in ((2, 1.0), (3, 1.2), (4, 1.5)):
        key = f"--endpoint.rule{rule}.min-trailing-silence"
        pattern = re.escape(key) + r"=[^\s]+"
        if re.search(pattern, config):
            config = re.sub(pattern, f"{key}={delay}", config)
        else:
            config += f"\n{key}={delay}\n"
    config_path.write_text(config, encoding="utf-8")
    print(f"Installed speech recognition: {destination}", flush=True)


def install_assets(force=False, profile=DEFAULT_PROFILE):
    install_recognition(profile, force)
    install_command_model(force)
    models = model_directory()
    if force or not voice_ready():
        for suffix in (".onnx", ".onnx.json"):
            destination = models / (VOICE_NAME + suffix)
            download(VOICE_BASE + destination.name, destination)
    card = models / "alan-MODEL_CARD.txt"
    if force or not card.exists():
        download(VOICE_BASE + "MODEL_CARD", card)
    if not assets_ready(profile):
        raise ValueError("Voice files are incomplete. Run Repair JARVIS.cmd again.")
    print(f"Installed speech recognition: {recognition_path(profile)}", flush=True)
    print(f"Installed British English voice: {voice_path()}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repair", action="store_true", help="Download fresh copies of all model files")
    parser.add_argument("--profile", choices=RECOGNITION_PROFILES, default=DEFAULT_PROFILE)
    parser.add_argument("--recognition-only", action="store_true")
    parser.add_argument("--command-model-only", action="store_true")
    args = parser.parse_args()
    if args.command_model_only:
        install_command_model(args.repair)
    elif args.recognition_only:
        install_recognition(args.profile, args.repair)
    else:
        install_assets(force=args.repair, profile=args.profile)
