"""Control de rondas y clasificación para el benchmark experimental."""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any


INTENTIONAL = "intentional"
REST = "rest"


@dataclass
class Trial:
    number: int
    phase: str
    duration_seconds: int
    started_at: float
    attempt_marker_at: float | None = None
    activation_count: int = 0
    first_detection_at: float | None = None
    target_activated: bool = False


class TrialManager:
    """Genera rondas alternadas y produce filas con el esquema CSV actual."""

    def __init__(
        self,
        participant_id: str,
        session_id: str,
        trials_per_phase: int,
        intentional_duration_seconds: int,
        rest_duration_seconds: int,
        usa_lentes: str = "",
    ) -> None:
        self.participant_id = participant_id
        self.session_id = session_id
        self.trials_per_phase = trials_per_phase
        self.intentional_duration_seconds = intentional_duration_seconds
        self.rest_duration_seconds = rest_duration_seconds
        self.usa_lentes = usa_lentes
        self.total_trials = trials_per_phase * 2
        self.next_trial_number = 1
        self.current: Trial | None = None

    def start_next(self, now: float | None = None) -> Trial | None:
        if self.current is not None:
            raise RuntimeError("La ronda actual aún no ha terminado.")
        if self.next_trial_number > self.total_trials:
            return None

        number = self.next_trial_number
        phase = INTENTIONAL if number % 2 == 1 else REST
        duration = (
            self.intentional_duration_seconds
            if phase == INTENTIONAL
            else self.rest_duration_seconds
        )
        self.current = Trial(
            number=number,
            phase=phase,
            duration_seconds=duration,
            started_at=time.monotonic() if now is None else now,
        )
        self.next_trial_number += 1
        return self.current

    def mark_attempt_started(self, now: float | None = None) -> bool:
        trial = self.current
        if (
            trial is None
            or trial.phase != INTENTIONAL
            or trial.attempt_marker_at is not None
        ):
            return False
        trial.attempt_marker_at = time.monotonic() if now is None else now
        return True

    def register_selection(
        self,
        confidence: float,
        now: float | None = None,
    ) -> bool:
        trial = self.current
        if trial is None:
            return False
        event_time = time.monotonic() if now is None else now

        if trial.phase == REST:
            trial.activation_count += 1
            return False

        if trial.attempt_marker_at is None:
            return False
        deadline = trial.attempt_marker_at + trial.duration_seconds
        if not trial.attempt_marker_at < event_time <= deadline:
            return False

        trial.activation_count += 1
        if trial.first_detection_at is None:
            trial.first_detection_at = event_time
        if not trial.target_activated:
            trial.target_activated = True
            return True
        return False

    def finish_current(
        self,
        attempt_made: bool | None = None,
        now: float | None = None,
    ) -> dict[str, Any]:
        trial = self._require_current()
        if trial.phase == INTENTIONAL and attempt_made is None:
            raise ValueError("La ronda intencional requiere confirmación.")
        if trial.phase == REST and attempt_made is not None:
            raise ValueError("El descanso no tiene intento intencional.")

        ended_at = time.monotonic() if now is None else now
        duration_ms = max(0, round((ended_at - trial.started_at) * 1000))
        if trial.phase == REST:
            result = "FP" if trial.activation_count else "TN"
            activations = trial.activation_count
            response_ms = ""
        else:
            if not attempt_made or trial.attempt_marker_at is None:
                result = "EXCLUIDA"
                activations = ""
                response_ms = ""
            elif trial.first_detection_at is None:
                result = "FN"
                activations = 0
                response_ms = ""
            else:
                result = "TP"
                activations = trial.activation_count
                response_ms = max(
                    0,
                    round(
                        (trial.first_detection_at - trial.attempt_marker_at)
                        * 1000
                    ),
                )

        row = {
            "participante": self.participant_id,
            "usa_lentes": self.usa_lentes,
            "sesion": self.session_id,
            "prueba": trial.number,
            "fase": "intento" if trial.phase == INTENTIONAL else "descanso",
            "resultado": result,
            "activaciones": activations,
            "tiempo_respuesta_ms": response_ms,
            "duracion_ms": duration_ms,
        }
        self.current = None
        return row

    def interrupt_current(self, now: float | None = None) -> dict[str, Any] | None:
        if self.current is None:
            return None
        trial = self.current
        ended_at = time.monotonic() if now is None else now
        row = {
            "participante": self.participant_id,
            "usa_lentes": self.usa_lentes,
            "sesion": self.session_id,
            "prueba": trial.number,
            "fase": "intento" if trial.phase == INTENTIONAL else "descanso",
            "resultado": "INTERRUMPIDA",
            "activaciones": (
                trial.activation_count
                if trial.phase == REST
                else (
                    trial.activation_count
                    if trial.attempt_marker_at is not None
                    else ""
                )
            ),
            "tiempo_respuesta_ms": "",
            "duracion_ms": max(
                0,
                round((ended_at - trial.started_at) * 1000),
            ),
        }
        self.current = None
        return row

    def _require_current(self) -> Trial:
        if self.current is None:
            raise RuntimeError("No hay una ronda activa.")
        return self.current
