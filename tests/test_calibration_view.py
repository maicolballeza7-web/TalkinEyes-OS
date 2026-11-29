from types import SimpleNamespace

from calibration.calibration import Calibrador
from ui import calibration_view
from ui.calibration_view import CalibrationUI


def test_ui_solo_avanza_con_muestras_aceptadas(monkeypatch) -> None:
    ui = CalibrationUI.__new__(CalibrationUI)
    ui.activa = True
    ui.camara = SimpleNamespace(read=lambda: SimpleNamespace(shape=(1, 1, 3)))
    ui.detector = SimpleNamespace(detect=lambda frame: None)
    ui.extractor = SimpleNamespace(
        extraer_ojo_izquierdo=lambda resultados: [],
        extraer_ojo_derecho=lambda resultados: [],
    )
    ui.fase = 0
    ui.frames_fase = 0
    ui.intentos_fase = 0
    ui.max_intentos_fase = 300
    ui.timer_id = None
    ui.calibrador = Calibrador()
    ui.instrucciones = SimpleNamespace(config=lambda **kwargs: None)
    ui.ventana = SimpleNamespace(after=lambda delay, callback: "timer")
    ui.on_fallida = lambda: None
    ui.on_terminado = lambda: None

    ear_values = iter([float("nan"), 0.30])
    monkeypatch.setattr(
        calibration_view,
        "calcular_ear_promedio",
        lambda *args: next(ear_values),
    )

    ui._bucle()
    assert ui.frames_fase == 0
    assert ui.calibrador.ears_abiertos == []

    ui._bucle()
    assert ui.frames_fase == 1
    assert ui.calibrador.ears_abiertos == [0.30]
