"""Métricas del benchmark calculadas desde filas del CSV actual."""

from __future__ import annotations

from collections.abc import Iterable, Mapping


def calculate_metrics(
    rows: Iterable[Mapping[str, str]],
) -> dict[str, int | float | None]:
    tp = fn = fp = tn = 0
    activation_count = 0
    rest_duration_ms = 0

    for row in rows:
        result = row.get("resultado", "")
        phase = row.get("fase", "")
        if result == "TP":
            tp += 1
        elif result == "FN":
            fn += 1
        elif result == "FP":
            fp += 1
        elif result == "TN":
            tn += 1

        if phase == "descanso":
            duration = row.get("duracion_ms", "")
            if duration:
                rest_duration_ms += int(duration)
            activations = row.get("activaciones", "")
            if activations:
                activation_count += int(activations)

    return {
        "sensitivity": _ratio(tp, tp + fn),
        "specificity": _ratio(tn, tn + fp),
        "precision": _ratio(tp, tp + fp),
        "accuracy": _ratio(tp + tn, tp + tn + fp + fn),
        "false_positives_per_minute": (
            _ratio(activation_count, rest_duration_ms / 60_000)
            if rest_duration_ms
            else None
        ),
    }


def _ratio(numerator: int | float, denominator: int | float) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator
