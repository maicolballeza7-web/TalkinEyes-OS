"""Configuración del benchmark experimental."""

from pathlib import Path


EXPERIMENTAL_DIR = Path(__file__).resolve().parent
DATA_DIR = EXPERIMENTAL_DIR / "data"
RESULTS_CSV = DATA_DIR / "pilot_results.csv"
RESULTS_BACKUP_PREFIX = "pilot_results_legacy_backup"
PARTICIPANT_PROFILE_DIR = DATA_DIR / "profiles"

CAMERA_INDEX = 0
CAMERA_INTERVAL_MS = 10
TRIALS_PER_PHASE = 10
INTENTIONAL_DURATION_SECONDS = 8
REST_DURATION_SECONDS = 5
TRAINING_DURATION_SECONDS = 10
COOLDOWN_SECONDS = 1.5
ATTEMPT_MARKER_KEY = "<F8>"
ATTEMPT_MARKER_ALTERNATE_KEY = "<space>"
TRAINING_KEY = "<F9>"
WINDOW_SIZE = "1000x600"


def participant_profile_path(participant_id: str) -> Path:
    """Devuelve la ruta aislada del perfil del participante."""
    if (
        not participant_id
        or not participant_id.isascii()
        or not participant_id.isdigit()
    ):
        raise ValueError("El identificador del participante debe ser numérico.")
    return PARTICIPANT_PROFILE_DIR / f"participant_{participant_id}.json"
