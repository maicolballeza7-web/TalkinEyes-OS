"""Registro CSV del benchmark y migración conservadora de esquemas anteriores."""

from __future__ import annotations

import csv
from datetime import datetime
import os
from pathlib import Path
import shutil
import tempfile
from typing import Any
from uuid import uuid4

from experimental.config import RESULTS_BACKUP_PREFIX


CSV_FIELDS = (
    "participante",
    "usa_lentes",
    "sesion",
    "prueba",
    "fase",
    "resultado",
    "activaciones",
    "tiempo_respuesta_ms",
    "duracion_ms",
)

PRE_GLASSES_CSV_FIELDS = (
    "participante",
    "sesion",
    "prueba",
    "fase",
    "resultado",
    "activaciones",
    "tiempo_respuesta_ms",
    "duracion_ms",
)

LEGACY_CSV_FIELDS = (
    "participant_id",
    "session_id",
    "trial",
    "phase",
    "attempt_made",
    "selection_detected",
    "correct",
    "elapsed_ms",
    "round_duration_ms",
    "confidence",
    "false_activation_count",
    "event_classification",
)

PREVIOUS_CSV_FIELDS = LEGACY_CSV_FIELDS + (
    "round_started_monotonic",
    "attempt_marker_monotonic",
    "selection_monotonic_times",
    "pre_attempt_activations",
    "post_attempt_activations",
)


class TrialLogger:
    """Añade resultados, conserva un respaldo al migrar y no borra otros datos."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_header()

    @staticmethod
    def new_session_id() -> str:
        return str(uuid4())

    def append(self, row: dict[str, Any]) -> None:
        """Guarda una fila con el esquema único del benchmark."""
        with self.path.open("a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
            writer.writerow({field: row.get(field, "") for field in CSV_FIELDS})
            file.flush()
            os.fsync(file.fileno())

    def clear(self) -> None:
        """Borra el CSV actual y solo los respaldos generados por migraciones."""
        if self.path.exists():
            self.path.unlink()
        for backup in self._backup_paths():
            backup.unlink()
        self._ensure_header()

    def read_session(self, session_id: str) -> list[dict[str, str]]:
        with self.path.open("r", newline="", encoding="utf-8") as file:
            return [
                row
                for row in csv.DictReader(file)
                if row["sesion"] == session_id
            ]

    def _ensure_header(self) -> None:
        if not self.path.exists() or self.path.stat().st_size == 0:
            with self.path.open("w", newline="", encoding="utf-8") as file:
                csv.writer(file).writerow(CSV_FIELDS)
            return

        with self.path.open("r", newline="", encoding="utf-8") as file:
            header = tuple(next(csv.reader(file), []))
        if header == CSV_FIELDS:
            return
        if header not in (
            PRE_GLASSES_CSV_FIELDS,
            LEGACY_CSV_FIELDS,
            PREVIOUS_CSV_FIELDS,
        ):
            raise ValueError(f"Esquema CSV desconocido en {self.path}.")
        self._migrate_legacy_file(header)

    def _migrate_legacy_file(self, header: tuple[str, ...]) -> None:
        backup_path = self._create_backup()
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                newline="",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                writer = csv.DictWriter(temporary_file, fieldnames=CSV_FIELDS)
                writer.writeheader()
                with self.path.open("r", newline="", encoding="utf-8") as source:
                    for old_row in csv.DictReader(source):
                        if header == PRE_GLASSES_CSV_FIELDS:
                            writer.writerow(
                                {
                                    field: old_row.get(field, "")
                                    for field in CSV_FIELDS
                                }
                            )
                        else:
                            writer.writerow(
                                self._convert_legacy_row(
                                    old_row,
                                    has_marker_schema=header == PREVIOUS_CSV_FIELDS,
                                )
                            )
                temporary_file.flush()
                os.fsync(temporary_file.fileno())
            os.replace(temporary_path, self.path)
        except (OSError, UnicodeError, csv.Error, ValueError):
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()
            raise

        if not backup_path.exists():
            raise OSError("No se pudo conservar el respaldo del CSV histórico.")

    def _create_backup(self) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup = self.path.with_name(f"{RESULTS_BACKUP_PREFIX}_{timestamp}.csv")
        shutil.copy2(self.path, backup)
        return backup

    def _backup_paths(self) -> list[Path]:
        return sorted(
            self.path.parent.glob(f"{RESULTS_BACKUP_PREFIX}_*.csv")
        )

    @staticmethod
    def _convert_legacy_row(
        row: dict[str, str],
        has_marker_schema: bool,
    ) -> dict[str, str]:
        old_phase = row.get("phase", "")
        phase = {
            "intentional": "intento",
            "intento": "intento",
            "rest": "descanso",
            "descanso": "descanso",
        }.get(old_phase, "")
        old_result = row.get("event_classification", "")

        if old_result in {"EXCLUDED_NOT_ATTEMPTED", "EXCLUIDA"}:
            result = "EXCLUIDA"
        elif old_result in {"INTERRUPTED", "INTERRUMPIDA"}:
            result = "INTERRUMPIDA"
        elif phase == "descanso":
            result = old_result if old_result in {"FP", "TN"} else ""
        elif phase == "intento":
            marker_exists = bool(row.get("attempt_marker_monotonic", ""))
            attempt_confirmed = row.get("attempt_made") == "1"
            if marker_exists and attempt_confirmed and old_result in {"TP", "FN"}:
                result = old_result
            elif not has_marker_schema and attempt_confirmed:
                result = old_result if old_result in {"TP", "FN"} else ""
            else:
                result = "EXCLUIDA"
        else:
            result = ""

        if phase == "descanso":
            activations = row.get("false_activation_count", "")
            if not activations and result == "FP":
                activations = "1"
        elif result == "TP":
            activations = row.get("post_attempt_activations", "") or "1"
        elif result == "FN":
            activations = "0"
        else:
            activations = ""

        response = row.get("elapsed_ms", "") if result == "TP" else ""
        return {
            "participante": row.get("participant_id", ""),
            "usa_lentes": "",
            "sesion": row.get("session_id", ""),
            "prueba": row.get("trial", ""),
            "fase": phase,
            "resultado": result,
            "activaciones": activations,
            "tiempo_respuesta_ms": response,
            "duracion_ms": row.get("round_duration_ms", ""),
        }
