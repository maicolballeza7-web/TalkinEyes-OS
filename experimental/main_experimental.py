"""Punto de entrada aislado para TalkinEyes Experimental Benchmark.

Desde la raíz del proyecto:
    python -m experimental.main_experimental
"""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
import time
import traceback

import cv2
from PIL import Image

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from calibration.user_profile import UserProfile
from core.blink_engine import BlinkEngine
from core.camera import Camera
from core.confidence import ConfidenceCalculator
from core.ear import calcular_ear_promedio
from core.face_detection import FaceDetector
from core.head_pose import HeadPoseEstimator
from core.landmarks import LandmarksExtractor
from ui.calibration_view import CalibrationUI

from experimental.config import (
    CAMERA_INDEX,
    CAMERA_INTERVAL_MS,
    COOLDOWN_SECONDS,
    ATTEMPT_MARKER_KEY,
    ATTEMPT_MARKER_ALTERNATE_KEY,
    INTENTIONAL_DURATION_SECONDS,
    REST_DURATION_SECONDS,
    RESULTS_CSV,
    TRAINING_DURATION_SECONDS,
    TRAINING_KEY,
    TRIALS_PER_PHASE,
    participant_profile_path,
)
from experimental.game import ExperimentalGame
from experimental.metrics import calculate_metrics
from experimental.trial_logger import TrialLogger
from experimental.trial_manager import INTENTIONAL, REST, TrialManager


class _CalibrationCameraPreview:
    """Adapta la cámara existente para mostrar cada frame leído al calibrar."""

    def __init__(self, camera: Camera, on_frame) -> None:
        self.camera = camera
        self.on_frame = on_frame

    def read(self):
        frame = self.camera.read()
        self.on_frame(frame)
        return frame


class ExperimentalBenchmark:
    """Conecta los componentes originales al flujo experimental."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.camera = Camera(CAMERA_INDEX)
        self.detector = FaceDetector()
        self.extractor = LandmarksExtractor()
        self.head_pose = HeadPoseEstimator()
        self.blink_engine = BlinkEngine()
        self.confidence = ConfidenceCalculator()
        self.profile = UserProfile()
        self.profile_path: Path | None = None
        self.calibrated = False

        self.logger = TrialLogger(RESULTS_CSV)
        self.game = ExperimentalGame(
            root,
            on_calibrate=self.start_calibration,
            on_start=self.start_session,
            on_training=self.start_training,
            on_attempt_response=self.finish_intentional_trial,
            on_mark_attempt=self.mark_attempt_started,
            on_clear_data=self.clear_participant_calibration,
            marker_key=ATTEMPT_MARKER_KEY,
            marker_alternate_key=ATTEMPT_MARKER_ALTERNATE_KEY,
            training_key=TRAINING_KEY,
            on_training_retry=self.retry_training,
            on_training_back=self.return_from_training,
        )
        self.game.on_close = self.close

        self.calibration_ui: CalibrationUI | None = None
        self.calibrating = False
        self.camera_loop_id: str | None = None
        self.round_timer_id: str | None = None
        self.round_countdown_id: str | None = None
        self.round_deadline: float | None = None
        self.training_timer_id: str | None = None
        self.training_countdown_id: str | None = None
        self.training_deadline: float | None = None
        self.training_countdown = 0
        self.round_ended_at: float | None = None
        self.camera_open = False
        self.closed = False
        self.accepting_events = False
        self.last_selection_time = 0.0
        self.manager: TrialManager | None = None
        self.session_id: str | None = None
        self.participant_id = ""
        self.wears_glasses = ""
        self.session_detected_count = 0
        self.training_detected_count = 0
        self.mode = "idle"
        self.training_blink_engine: BlinkEngine | None = None
        self.last_training_selection_time = 0.0
        self.training_detected = False

        self.game.set_status(
            "Introduce el número del participante e inicia la calibración."
        )

    def start_calibration(
        self,
        participant_id: str,
        wears_glasses: str,
    ) -> None:
        if self.calibrating:
            return
        try:
            self.participant_id = participant_id
            self.wears_glasses = wears_glasses
            self.profile_path = participant_profile_path(participant_id)
            self.profile_path.parent.mkdir(parents=True, exist_ok=True)
            self.profile = UserProfile(str(self.profile_path))
            self.calibrated = False
            self._open_camera()
            self._reset_blink_state()
            self.calibrating = True
            self.mode = "calibrating"
            self.accepting_events = False
            self.game.show_calibration()
            self._schedule_camera_loop()
            self.calibration_ui = CalibrationUI(
                ventana=self.root,
                camara=_CalibrationCameraPreview(
                    self.camera,
                    self._show_camera_frame,
                ),
                detector=self.detector,
                on_terminado=self._calibration_finished,
                on_fallida=self._calibration_failed,
            )
            self.calibration_ui.perfil = self.profile
            self.calibration_ui.iniciar()
        except Exception as error:
            self.calibrating = False
            self.mode = "idle"
            self.game.show_home()
            self.game.set_status(
                f"No se pudo iniciar calibración: {error}",
                error=True,
            )

    def _calibration_finished(self) -> None:
        self.calibrating = False
        self._reset_blink_state()
        if self.calibration_ui is not None:
            self.calibration_ui.detener()

        if self.profile_path is None:
            self._calibration_failed(
                "No se encontró la ruta del perfil del participante."
            )
            return
        calibrated_profile = UserProfile(str(self.profile_path))
        calibration = self.calibration_ui.calibrador if self.calibration_ui else None
        if (
            calibration is None
            or not calibration.ears_abiertos
            or not calibration.ears_cerrados
            or not calibrated_profile.cargar()
        ):
            self._calibration_failed()
            return

        expected_close, expected_reopen = calibration.calcular_umbrales()
        expected_baseline = sum(calibration.ears_abiertos) / len(
            calibration.ears_abiertos
        )
        expected_closed = sum(calibration.ears_cerrados) / len(
            calibration.ears_cerrados
        )
        if (
            abs(calibrated_profile.ear_baseline - expected_baseline) > 1e-9
            or abs(calibrated_profile.ear_closed - expected_closed) > 1e-9
            or abs(calibrated_profile.umbral_cierre - expected_close) > 1e-9
            or abs(calibrated_profile.umbral_reapertura - expected_reopen) > 1e-9
        ):
            self._calibration_failed(
                "No se pudo verificar el perfil guardado tras calibrar."
            )
            return

        self.profile = calibrated_profile
        self.calibrated = True
        self._apply_profile()
        self.mode = "idle"
        self.game.show_post_calibration()
        self.game.set_status(
            "Calibración guardada en "
            f"data/profiles/participant_{self.participant_id}.json"
        )

    def _calibration_failed(self, message: str = "Falló la calibración.") -> None:
        self.calibrating = False
        self.mode = "idle"
        self.accepting_events = False
        self._reset_blink_state()
        if self.calibration_ui is not None:
            self.calibration_ui.detener()
        self.game.show_home()
        self.game.set_status(message, error=True)

    def start_session(self) -> None:
        if not self.calibrated or not self.participant_id:
            self.game.show_error("Completa la calibración antes de iniciar.")
            return
        try:
            self._open_camera()
            self.manager = TrialManager(
                participant_id=self.participant_id,
                session_id=self.logger.new_session_id(),
                trials_per_phase=TRIALS_PER_PHASE,
                intentional_duration_seconds=INTENTIONAL_DURATION_SECONDS,
                rest_duration_seconds=REST_DURATION_SECONDS,
                usa_lentes=self.wears_glasses,
            )
            self.session_id = self.manager.session_id
            self.session_detected_count = 0
            self.game.reset_score()
            self._reset_blink_state()
            self.mode = "testing"
            self._schedule_camera_loop()
            self._start_next_trial()
        except Exception as error:
            self._stop_session_after_error(f"No se pudo iniciar la sesión: {error}")

    def start_training(self) -> None:
        retrying = (
            self.mode == "training_timeout"
            and self.game.active_view == "training"
        )
        if (
            not (
                retrying
                or (
                    self.game.active_view == "activities"
                    and self.mode == "idle"
                )
            )
            or not self.calibrated
            or not self.camera_open
            or self.manager is not None
        ):
            self.game.show_error("Completa la calibración antes del entrenamiento.")
            return
        if self.training_timer_id is not None:
            self.root.after_cancel(self.training_timer_id)
        if self.training_countdown_id is not None:
            self.root.after_cancel(self.training_countdown_id)
        self.training_blink_engine = BlinkEngine()
        self.training_blink_engine.umbral_cierre = self.profile.umbral_cierre
        self.training_blink_engine.umbral_reapertura = (
            self.profile.umbral_reapertura
        )
        self.last_training_selection_time = 0.0
        self.training_detected = False
        self.training_detected_count = 0
        self.mode = "training"
        self.accepting_events = False
        self.training_deadline = time.monotonic() + TRAINING_DURATION_SECONDS
        self.training_countdown = TRAINING_DURATION_SECONDS
        self.game.show_training(TRAINING_DURATION_SECONDS)
        self.training_timer_id = self.root.after(
            TRAINING_DURATION_SECONDS * 1000,
            self._training_timed_out,
        )
        self._tick_training_countdown()
        self._schedule_camera_loop()

    def _finish_training(self) -> None:
        if self.training_timer_id is not None:
            self.root.after_cancel(self.training_timer_id)
        if self.training_countdown_id is not None:
            self.root.after_cancel(self.training_countdown_id)
        self.training_timer_id = None
        self.training_countdown_id = None
        self.mode = "idle"
        self.training_blink_engine = None
        self.game.finish_training()

    def _training_timed_out(self) -> None:
        self.training_timer_id = None
        if self.training_countdown_id is not None:
            self.root.after_cancel(self.training_countdown_id)
            self.training_countdown_id = None
        self.mode = "training_timeout"
        self.game.show_training_timeout()

    def _tick_training_countdown(self) -> None:
        if self.mode != "training" or self.training_deadline is None:
            return
        remaining = max(
            0,
            int(self.training_deadline - time.monotonic() + 0.999),
        )
        if remaining != self.training_countdown:
            self.training_countdown = remaining
            self.game.show_training_countdown(remaining)
        self.training_countdown_id = self.root.after(
            100,
            self._tick_training_countdown,
        )

    def retry_training(self) -> None:
        if self.mode == "training_timeout":
            self.start_training()

    def return_from_training(self) -> None:
        if self.mode in {"training", "training_timeout"}:
            self._finish_training()

    def _start_next_trial(self) -> None:
        if self.manager is None:
            return
        trial = self.manager.start_next()
        if trial is None:
            self._show_session_results()
            return

        self.accepting_events = True
        self.mode = "testing"
        self.round_ended_at = None
        self.game.show_trial(
            trial.number,
            self.manager.total_trials,
            trial.phase,
            trial.duration_seconds,
        )
        self._start_round_countdown(trial.duration_seconds)

    def _start_round_countdown(self, seconds: int) -> None:
        if self.round_timer_id is not None:
            self.root.after_cancel(self.round_timer_id)
        if self.round_countdown_id is not None:
            self.root.after_cancel(self.round_countdown_id)
        self.round_deadline = time.monotonic() + seconds
        self.round_timer_id = self.root.after(
            seconds * 1000,
            self._round_time_elapsed,
        )
        self._tick_round_countdown()

    def _tick_round_countdown(self) -> None:
        if self.round_deadline is None or not self.accepting_events:
            return
        remaining = max(0, int(self.round_deadline - time.monotonic() + 0.999))
        self.game.show_countdown(remaining)
        self.round_countdown_id = self.root.after(
            100,
            self._tick_round_countdown,
        )

    def _round_time_elapsed(self) -> None:
        self.round_timer_id = None
        if self.round_countdown_id is not None:
            self.root.after_cancel(self.round_countdown_id)
            self.round_countdown_id = None
        self.accepting_events = False
        self.round_ended_at = time.monotonic()
        if self.manager is None or self.manager.current is None:
            return

        if self.manager.current.phase == INTENTIONAL:
            if self.manager.current.attempt_marker_at is None:
                self._finish_round(attempt_made=False)
            else:
                self.game.show_attempt_confirmation()
        else:
            self._finish_round(attempt_made=None)

    def finish_intentional_trial(self, attempt_made: bool) -> None:
        if (
            self.manager is None
            or self.manager.current is None
            or self.manager.current.phase != INTENTIONAL
        ):
            self.game.show_error("No hay una ronda intencional por confirmar.")
            return
        self._finish_round(attempt_made)

    def mark_attempt_started(self) -> None:
        manager = self.manager
        if (
            not self.accepting_events
            or manager is None
            or manager.current is None
            or manager.current.phase != INTENTIONAL
        ):
            return
        if manager.mark_attempt_started():
            self.game.show_attempt_marked(INTENTIONAL_DURATION_SECONDS)
            self._start_round_countdown(INTENTIONAL_DURATION_SECONDS)

    def _finish_round(self, attempt_made: bool | None) -> None:
        if self.manager is None:
            return
        try:
            row = self.manager.finish_current(
                attempt_made,
                now=self.round_ended_at,
            )
            self.logger.append(row)
        except Exception as error:
            self._stop_session_after_error(f"No se pudo guardar la ronda: {error}")
            return
        self._start_next_trial()

    def _selection_received(self, confidence: float) -> None:
        if self.mode == "training":
            if self.training_detected:
                return
            self.training_detected = True
            self.training_detected_count += 1
            self.game.update_training_score(self.training_detected_count)
            self.game.show_training_detected()
            if self.training_timer_id is not None:
                self.root.after_cancel(self.training_timer_id)
                self.training_timer_id = None
            if self.training_countdown_id is not None:
                self.root.after_cancel(self.training_countdown_id)
                self.training_countdown_id = None
            self.training_timer_id = self.root.after(
                1500,
                self._finish_training,
            )
            return

        manager = self.manager
        if (
            not self.accepting_events
            or manager is None
            or manager.current is None
        ):
            print("Selección del motor ignorada: no hay una ronda activa.")
            return

        phase = manager.current.phase
        activate = manager.register_selection(confidence)
        self.session_detected_count += 1
        self.game.update_selection(
            phase,
            manager.current.activation_count,
            activate,
            0,
            manager.current.activation_count,
            score=self.session_detected_count,
        )

    def _camera_loop(self) -> None:
        self.camera_loop_id = None
        if self.closed or not self.camera_open:
            return
        if self.calibrating:
            self._schedule_camera_loop()
            return

        try:
            frame = self.camera.read()
            results = self.detector.detect(frame)
            faces = results.multi_face_landmarks
            ear = None
            facing_forward = False

            if faces:
                face = faces[0]
                left_eye = self.extractor.extraer_ojo_izquierdo(results)
                right_eye = self.extractor.extraer_ojo_derecho(results)
                height, width = frame.shape[:2]
                ear = calcular_ear_promedio(
                    left_eye,
                    right_eye,
                    width,
                    height,
                )
                facing_forward, _, _ = self.head_pose.estimar(frame.shape, face)

            if self.mode == "training":
                engine = self.training_blink_engine
                if ear is None or not facing_forward:
                    if engine is not None:
                        self._reset_engine_state(engine)
                elif engine is not None and engine.procesar(ear):
                    blink_confidence = self.confidence.calcular(
                        engine.ultimo_blink_frames,
                        engine.ultimo_blink_ear,
                    )
                    if (
                        blink_confidence >= 0.50
                        and time.monotonic() - self.last_training_selection_time
                        > COOLDOWN_SECONDS
                    ):
                        self.last_training_selection_time = time.monotonic()
                        self._selection_received(blink_confidence)
            elif self.mode == "testing":
                if ear is None or not facing_forward:
                    self._reset_blink_state()
                elif self.blink_engine.procesar(ear):
                    blink_confidence = self.confidence.calcular(
                        self.blink_engine.ultimo_blink_frames,
                        self.blink_engine.ultimo_blink_ear,
                    )
                    if (
                        blink_confidence >= 0.50
                        and time.monotonic() - self.last_selection_time
                        > COOLDOWN_SECONDS
                    ):
                        self.last_selection_time = time.monotonic()
                        self._selection_received(blink_confidence)

            self._show_camera_frame(frame)
            self.game.set_status(
                "Rostro detectado." if facing_forward else "Ajusta tu rostro frente a la cámara.",
                error=not facing_forward,
            )
        except Exception as error:
            traceback.print_exc()
            self._handle_camera_error(error)
            return

        self._schedule_camera_loop()

    def _handle_camera_error(self, error: Exception) -> None:
        self._interrupt_current_trial()
        self.accepting_events = False
        if self.round_timer_id is not None:
            self.root.after_cancel(self.round_timer_id)
            self.round_timer_id = None
        if self.round_countdown_id is not None:
            self.root.after_cancel(self.round_countdown_id)
            self.round_countdown_id = None
        if self.training_timer_id is not None:
            self.root.after_cancel(self.training_timer_id)
            self.training_timer_id = None
        if self.training_countdown_id is not None:
            self.root.after_cancel(self.training_countdown_id)
            self.training_countdown_id = None
        self.camera_open = False
        self.camera.release()
        self.game.reset_camera()
        self.game.show_error(f"Falló la cámara o el procesamiento: {error}")

    def _stop_session_after_error(self, message: str) -> None:
        self._interrupt_current_trial()
        self.accepting_events = False
        if self.round_timer_id is not None:
            self.root.after_cancel(self.round_timer_id)
            self.round_timer_id = None
        if self.round_countdown_id is not None:
            self.root.after_cancel(self.round_countdown_id)
            self.round_countdown_id = None
        self.game.show_error(message)

    def _interrupt_current_trial(self) -> None:
        if self.manager is None or self.manager.current is None:
            return
        row = self.manager.interrupt_current()
        try:
            if row is not None:
                self.logger.append(row)
        except OSError as error:
            print(f"No se pudo guardar la ronda interrumpida: {error}")
            self.game.show_error(f"No se pudo guardar la ronda interrumpida: {error}")

    def _show_session_results(self) -> None:
        self.accepting_events = False
        if self.session_id is None:
            self.game.show_error("No se encontró el identificador de sesión.")
            return
        try:
            rows = self.logger.read_session(self.session_id)
            self.game.show_results(calculate_metrics(rows))
        except (OSError, ValueError, KeyError) as error:
            self.game.show_error(f"No se pudieron calcular las métricas: {error}")

    def _open_camera(self) -> None:
        if not self.camera_open:
            self.camera.open()
            self.camera_open = True

    def _show_camera_frame(self, frame) -> None:
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        self.game.update_camera(Image.fromarray(frame_rgb))

    def _schedule_camera_loop(self) -> None:
        if (
            not self.closed
            and self.camera_open
            and self.camera_loop_id is None
        ):
            self.camera_loop_id = self.root.after(
                CAMERA_INTERVAL_MS,
                self._camera_loop,
            )

    def _apply_profile(self) -> None:
        self.blink_engine.umbral_cierre = self.profile.umbral_cierre
        self.blink_engine.umbral_reapertura = self.profile.umbral_reapertura

    def _reset_blink_state(self) -> None:
        self._reset_engine_state(self.blink_engine)

    @staticmethod
    def _reset_engine_state(engine: BlinkEngine) -> None:
        engine.estado_anterior = "abierto"
        engine.frames_cerrados = 0
        engine.min_ear_actual = 1.0

    def clear_participant_calibration(self, participant_id: str) -> bool:
        try:
            profile_path = participant_profile_path(participant_id)
        except ValueError as error:
            messagebox.showerror("Borrar calibración", str(error))
            return False

        try:
            with profile_path.open("r+", encoding="utf-8") as profile_file:
                profile_file.truncate(0)
        except FileNotFoundError:
            messagebox.showinfo(
                "Borrar calibración",
                f"No existe un JSON de calibración para el participante "
                f"{participant_id}.",
            )
            if participant_id == self.participant_id:
                self.calibrated = False
                self.game.show_home()
                self.game.set_status(
                    "No hay calibración guardada. Calibra antes de iniciar.",
                    error=True,
                )
            return False
        except OSError as error:
            messagebox.showerror(
                "Error al borrar calibración",
                f"No se pudo vaciar el perfil del participante: {error}",
            )
            return False

        if participant_id == self.participant_id:
            self.calibrated = False
            self.profile = UserProfile(str(profile_path))
            self.game.show_home()
            self.game.set_status(
                f"Calibración vaciada: "
                f"data/profiles/participant_{participant_id}.json. "
                "Vuelve a calibrarte antes de iniciar.",
                error=True,
            )
        return True

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.accepting_events = False
        if self.camera_loop_id is not None:
            self.root.after_cancel(self.camera_loop_id)
            self.camera_loop_id = None
        if self.round_timer_id is not None:
            self.root.after_cancel(self.round_timer_id)
            self.round_timer_id = None
        if self.round_countdown_id is not None:
            self.root.after_cancel(self.round_countdown_id)
            self.round_countdown_id = None
        if self.training_timer_id is not None:
            self.root.after_cancel(self.training_timer_id)
            self.training_timer_id = None
        if self.training_countdown_id is not None:
            self.root.after_cancel(self.training_countdown_id)
            self.training_countdown_id = None
        if self.calibration_ui is not None:
            self.calibration_ui.detener()
        self._interrupt_current_trial()
        self.camera.release()
        self.detector.close()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    try:
        ExperimentalBenchmark(root)
    except Exception as error:
        root.destroy()
        raise RuntimeError(f"No se pudo iniciar el benchmark: {error}") from error
    root.mainloop()


if __name__ == "__main__":
    main()
