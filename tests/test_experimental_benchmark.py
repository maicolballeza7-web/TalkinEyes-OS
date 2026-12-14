import csv
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import experimental.config as experimental_config
from core.blink_engine import BlinkEngine
from experimental import game as game_module
from experimental.config import (
    ATTEMPT_MARKER_ALTERNATE_KEY,
    ATTEMPT_MARKER_KEY,
    INTENTIONAL_DURATION_SECONDS,
    REST_DURATION_SECONDS,
    TRAINING_DURATION_SECONDS,
    TRAINING_KEY,
)
from experimental.game import ExperimentalGame, valid_participant_id
from experimental.main_experimental import (
    ExperimentalBenchmark,
    _CalibrationCameraPreview,
)
from experimental.metrics import calculate_metrics
from experimental.trial_logger import (
    CSV_FIELDS,
    LEGACY_CSV_FIELDS,
    PRE_GLASSES_CSV_FIELDS,
    PREVIOUS_CSV_FIELDS,
    TrialLogger,
)
from experimental.trial_manager import INTENTIONAL, REST, TrialManager
from calibration.user_profile import UserProfile


def crear_manager() -> TrialManager:
    return TrialManager(
        participant_id="01",
        session_id="session-1",
        trials_per_phase=10,
        intentional_duration_seconds=INTENTIONAL_DURATION_SECONDS,
        rest_duration_seconds=REST_DURATION_SECONDS,
        usa_lentes="Sí",
    )


@pytest.mark.parametrize("participant_id", ["01", "002", "900"])
def test_acepta_identificador_numerico(participant_id: str) -> None:
    assert valid_participant_id(participant_id)


@pytest.mark.parametrize("participant_id", ["", "P01", "1A", "-1", "１"])
def test_rechaza_identificador_no_numerico(participant_id: str) -> None:
    assert not valid_participant_id(participant_id)


def test_inicio_pide_y_envia_si_usa_lentes() -> None:
    app = ExperimentalGame.__new__(ExperimentalGame)
    app.participant_entry = SimpleNamespace(get=lambda: "07")
    app.glasses_var = SimpleNamespace(get=lambda: "")
    app.input_error = SimpleNamespace(config=Mock())
    app.on_calibrate = Mock()

    app._calibration_requested()

    app.on_calibrate.assert_not_called()
    app.input_error.config.assert_called_once_with(
        text="Selecciona si usas lentes."
    )

    app.glasses_var = SimpleNamespace(get=lambda: "Sí")
    app._calibration_requested()

    app.on_calibrate.assert_called_once_with("07", "Sí")


def test_duraciones_configuradas_y_rondas_alternadas() -> None:
    manager = crear_manager()
    intentional = manager.start_next(now=1.0)
    assert intentional.phase == INTENTIONAL
    assert intentional.duration_seconds == 8
    manager.finish_current(attempt_made=False, now=2.0)
    rest = manager.start_next(now=3.0)
    assert rest.phase == REST
    assert rest.duration_seconds == 5
    assert INTENTIONAL_DURATION_SECONDS == 8
    assert REST_DURATION_SECONDS == 5
    assert TRAINING_DURATION_SECONDS == 10


def test_intento_marcado_con_deteccion_dentro_de_8s_es_tp() -> None:
    manager = crear_manager()
    manager.start_next(now=100.0)
    assert manager.mark_attempt_started(now=101.0) is True
    assert manager.register_selection(0.9, now=108.0) is True
    row = manager.finish_current(attempt_made=True, now=109.0)

    assert tuple(row) == CSV_FIELDS
    assert row == {
        "participante": "01",
        "usa_lentes": "Sí",
        "sesion": "session-1",
        "prueba": 1,
        "fase": "intento",
        "resultado": "TP",
        "activaciones": 1,
        "tiempo_respuesta_ms": 7000,
        "duracion_ms": 9000,
    }


def test_intento_marcado_sin_deteccion_es_fn_y_sin_marca_es_excluida() -> None:
    manager = crear_manager()
    manager.start_next(now=0.0)
    manager.mark_attempt_started(now=1.0)
    fn_row = manager.finish_current(attempt_made=True, now=9.0)
    assert fn_row["resultado"] == "FN"
    assert fn_row["tiempo_respuesta_ms"] == ""

    manager.start_next(now=10.0)
    manager.finish_current(now=15.0)
    manager.start_next(now=15.0)
    unmarked_row = manager.finish_current(attempt_made=True, now=23.0)
    assert unmarked_row["resultado"] == "EXCLUIDA"
    assert unmarked_row["activaciones"] == ""
    assert unmarked_row["tiempo_respuesta_ms"] == ""


def test_deteccion_fuera_de_ventana_no_cuenta_como_tp() -> None:
    manager = crear_manager()
    manager.start_next(now=0.0)
    manager.mark_attempt_started(now=1.0)

    assert manager.register_selection(0.9, now=9.001) is False
    row = manager.finish_current(attempt_made=True, now=10.0)

    assert row["resultado"] == "FN"
    assert row["activaciones"] == 0


def test_descanso_clasifica_tn_fp_y_agrega_activaciones_sin_eventos() -> None:
    manager = crear_manager()
    manager.start_next(now=0.0)
    manager.finish_current(attempt_made=False, now=1.0)

    manager.start_next(now=1.0)
    tn = manager.finish_current(now=6.0)
    assert tn["fase"] == "descanso"
    assert tn["resultado"] == "TN"
    assert tn["activaciones"] == 0
    assert tn["duracion_ms"] == 5000

    manager.start_next(now=6.0)
    manager.finish_current(attempt_made=False, now=7.0)
    manager.start_next(now=7.0)
    for event_time in (8.0, 9.0, 10.0):
        manager.register_selection(0.8, now=event_time)
    fp = manager.finish_current(now=12.0)
    assert fp["resultado"] == "FP"
    assert fp["activaciones"] == 3
    assert fp["duracion_ms"] == 5000
    assert tuple(fp) == CSV_FIELDS


def test_marcadores_f8_y_espacio_usen_mismo_callback() -> None:
    class FakeRoot:
        def __init__(self) -> None:
            self.bindings = {}

        def bind(self, sequence, callback, **kwargs):
            self.bindings[sequence] = callback

    callback = Mock()
    root = FakeRoot()
    game = ExperimentalGame.__new__(ExperimentalGame)
    game.root = root
    game.marker_key = ATTEMPT_MARKER_KEY
    game.marker_alternate_key = ATTEMPT_MARKER_ALTERNATE_KEY
    game.on_mark_attempt = callback
    game.active_view = "trial"
    game.current_phase = INTENTIONAL
    game.on_start = Mock()
    game.on_training = Mock()
    game._bind_marker_shortcuts()

    assert ATTEMPT_MARKER_KEY == "<F8>"
    assert ATTEMPT_MARKER_ALTERNATE_KEY == "<space>"
    assert root.bindings["<space>"](SimpleNamespace()) == "break"
    assert root.bindings["<F8>"](SimpleNamespace()) == "break"
    assert callback.call_count == 2
    game.on_start.assert_not_called()
    game.on_training.assert_not_called()

    game.current_phase = REST
    assert root.bindings["<space>"](SimpleNamespace()) == "break"
    assert callback.call_count == 2


def test_f8_y_espacio_cercanos_solo_registran_un_marcador(
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        "experimental.trial_manager.time.monotonic",
        lambda: 33.25,
    )
    manager = crear_manager()
    trial = manager.start_next(now=0.0)
    assert trial is not None
    app = ExperimentalBenchmark.__new__(ExperimentalBenchmark)
    app.accepting_events = True
    app.manager = manager
    app.game = SimpleNamespace(show_attempt_marked=Mock())
    app.mode = "testing"
    app._start_round_countdown = Mock()
    game = ExperimentalGame.__new__(ExperimentalGame)
    game.on_mark_attempt = app.mark_attempt_started
    game.active_view = "trial"
    game.current_phase = INTENTIONAL

    game._marker_key_pressed(SimpleNamespace())
    marker = trial.attempt_marker_at
    game._marker_key_pressed(SimpleNamespace())

    assert marker == 33.25
    assert trial.attempt_marker_at == marker
    assert app._start_round_countdown.call_count == 1


def test_seleccion_valida_en_descanso_se_actualiza_sin_fallar() -> None:
    manager = crear_manager()
    manager.start_next(now=0.0)
    manager.finish_current(attempt_made=False, now=1.0)
    manager.start_next(now=1.0)
    app = ExperimentalBenchmark.__new__(ExperimentalBenchmark)
    app.accepting_events = True
    app.manager = manager
    app.game = SimpleNamespace(update_selection=Mock())
    app.mode = "testing"
    app.session_vp_count = 0

    app._selection_received(0.9)

    app.game.update_selection.assert_called_once_with(
        REST,
        1,
        False,
        0,
        1,
        score=0,
    )


def test_score_no_suma_deteccion_antes_del_marcador() -> None:
    manager = crear_manager()
    manager.start_next(now=0.0)
    app = ExperimentalBenchmark.__new__(ExperimentalBenchmark)
    app.accepting_events = True
    app.manager = manager
    app.game = SimpleNamespace(update_selection=Mock())
    app.mode = "testing"
    app.session_vp_count = 0

    app._selection_received(0.9)

    assert app.session_vp_count == 0
    assert manager.current.activation_count == 0
    app.game.update_selection.assert_called_once_with(
        INTENTIONAL,
        0,
        False,
        0,
        0,
        score=0,
    )


def test_score_solo_suma_un_tp_confirmado(monkeypatch) -> None:
    monkeypatch.setattr(
        "experimental.trial_manager.time.monotonic",
        lambda: 2.0,
    )
    manager = crear_manager()
    manager.start_next(now=0.0)
    manager.mark_attempt_started(now=1.0)
    app = ExperimentalBenchmark.__new__(ExperimentalBenchmark)
    app.accepting_events = True
    app.manager = manager
    app.mode = "testing"
    app.session_vp_count = 0
    app.logger = SimpleNamespace(append=Mock())
    app.game = SimpleNamespace(
        update_score=Mock(),
        update_selection=Mock(),
    )
    app._start_next_trial = Mock()

    app._selection_received(0.9)
    assert app.session_vp_count == 0
    app.game.update_selection.assert_called_once_with(
        INTENTIONAL,
        1,
        True,
        0,
        1,
        score=0,
    )

    app.round_ended_at = 9.0
    app._finish_round(attempt_made=True)

    assert app.session_vp_count == 1
    app.game.update_score.assert_called_once_with(1)
    assert app.logger.append.call_args.args[0]["resultado"] == "TP"


def test_score_no_suma_fp_en_descanso() -> None:
    manager = crear_manager()
    manager.start_next(now=0.0)
    manager.finish_current(attempt_made=False, now=1.0)
    manager.start_next(now=1.0)
    app = ExperimentalBenchmark.__new__(ExperimentalBenchmark)
    app.accepting_events = True
    app.manager = manager
    app.game = SimpleNamespace(update_selection=Mock())
    app.mode = "testing"
    app.session_vp_count = 0

    app._selection_received(0.9)

    assert manager.current.activation_count == 1
    assert app.session_vp_count == 0
    app.game.update_selection.assert_called_once_with(
        REST,
        1,
        False,
        0,
        1,
        score=0,
    )


def test_deteccion_de_entrenamiento_no_cuenta_como_vp() -> None:
    app = ExperimentalBenchmark.__new__(ExperimentalBenchmark)
    app.mode = "training"
    app.training_detected = False
    app.training_timer_id = None
    app.training_countdown_id = None
    app.root = SimpleNamespace(after=Mock(return_value="finish-timer"))
    app.game = SimpleNamespace(show_training_detected=Mock())

    app._selection_received(0.9)

    assert app.training_detected is True
    app.game.show_training_detected.assert_called_once()


def test_f9_solo_entrena_desde_menu_de_actividades() -> None:
    callback = Mock()
    game = ExperimentalGame.__new__(ExperimentalGame)
    game.active_view = "home"
    game.on_training = callback

    assert TRAINING_KEY == "<F9>"
    game._training_key_pressed(SimpleNamespace())
    callback.assert_not_called()

    game.active_view = "activities"
    game._training_key_pressed(SimpleNamespace())
    callback.assert_called_once()


def test_logger_usa_solo_el_esquema_simplificado(tmp_path) -> None:
    path = tmp_path / "pilot_results.csv"
    logger = TrialLogger(path)
    manager = crear_manager()
    manager.start_next(now=1.0)
    manager.mark_attempt_started(now=2.0)
    manager.register_selection(0.9, now=2.5)
    logger.append(manager.finish_current(attempt_made=True, now=9.0))

    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        row = next(reader)
        assert tuple(reader.fieldnames) == CSV_FIELDS
    assert len(row) == 9
    assert row["resultado"] == "TP"
    assert row["usa_lentes"] == "Sí"
    assert len(logger.read_session("session-1")) == 1


@pytest.mark.parametrize("legacy_fields", [LEGACY_CSV_FIELDS, PREVIOUS_CSV_FIELDS])
def test_migracion_crea_respaldo_y_conserva_filas(tmp_path, legacy_fields) -> None:
    path = tmp_path / "pilot_results.csv"
    old_row = {field: "" for field in legacy_fields}
    old_row.update(
        {
            "participant_id": "P02",
            "session_id": "old-session",
            "trial": "2",
            "phase": "rest",
            "event_classification": "FP",
            "false_activation_count": "3",
            "round_duration_ms": "5000",
        }
    )
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=legacy_fields)
        writer.writeheader()
        writer.writerow(old_row)
    original_contents = path.read_bytes()

    logger = TrialLogger(path)
    rows = logger.read_session("old-session")
    backups = list(tmp_path.glob("pilot_results_legacy_backup_*.csv"))

    assert len(backups) == 1
    assert backups[0].read_bytes() == original_contents
    assert rows[0] == {
        "participante": "P02",
        "usa_lentes": "",
        "usa_lentes": "",
        "sesion": "old-session",
        "prueba": "2",
        "fase": "descanso",
        "resultado": "FP",
        "activaciones": "3",
        "tiempo_respuesta_ms": "",
        "duracion_ms": "5000",
    }


def test_migracion_del_csv_actual_agrega_lentes_sin_perder_datos(tmp_path) -> None:
    path = tmp_path / "pilot_results.csv"
    old_row = {
        "participante": "03",
        "sesion": "session-old",
        "prueba": "4",
        "fase": "intento",
        "resultado": "TP",
        "activaciones": "1",
        "tiempo_respuesta_ms": "650",
        "duracion_ms": "8000",
    }
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=PRE_GLASSES_CSV_FIELDS)
        writer.writeheader()
        writer.writerow(old_row)
    original = path.read_bytes()

    rows = TrialLogger(path).read_session("session-old")
    backups = list(tmp_path.glob("pilot_results_legacy_backup_*.csv"))

    assert rows == [{**old_row, "usa_lentes": ""}]
    assert len(backups) == 1
    assert backups[0].read_bytes() == original


def test_migracion_esquema_con_marcador_excluye_intento_sin_marca(tmp_path) -> None:
    path = tmp_path / "pilot_results.csv"
    old_row = {field: "" for field in PREVIOUS_CSV_FIELDS}
    old_row.update(
        {
            "participant_id": "P02",
            "session_id": "old-session",
            "trial": "1",
            "phase": "intentional",
            "attempt_made": "1",
            "event_classification": "FN",
            "round_duration_ms": "8000",
        }
    )
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=PREVIOUS_CSV_FIELDS)
        writer.writeheader()
        writer.writerow(old_row)

    rows = TrialLogger(path).read_session("old-session")

    assert rows[0]["resultado"] == "EXCLUIDA"
    assert rows[0]["activaciones"] == ""
    assert rows[0]["tiempo_respuesta_ms"] == ""


def test_marcador_intencional_respeta_motor_y_cooldown() -> None:
    manager = crear_manager()
    manager.start_next(now=1.0)
    blink_engine = SimpleNamespace(
        estado_anterior="cerrado",
        frames_cerrados=7,
        min_ear_actual=0.09,
    )
    app = ExperimentalBenchmark.__new__(ExperimentalBenchmark)
    app.accepting_events = True
    app.manager = manager
    app.game = SimpleNamespace(show_attempt_marked=Mock())
    app.blink_engine = blink_engine
    app.last_selection_time = 12.5
    app.mode = "testing"
    app._start_round_countdown = Mock()

    app.mark_attempt_started()

    assert manager.current.attempt_marker_at is not None
    assert app._start_round_countdown.call_args.args == (8,)
    assert blink_engine.estado_anterior == "cerrado"
    assert blink_engine.frames_cerrados == 7
    assert blink_engine.min_ear_actual == 0.09
    assert app.last_selection_time == 12.5


def test_entrenamiento_usa_motor_aislado_tiene_10s_y_no_guarda() -> None:
    app = ExperimentalBenchmark.__new__(ExperimentalBenchmark)
    app.calibrated = True
    app.camera_open = True
    app.profile = SimpleNamespace(umbral_cierre=0.15, umbral_reapertura=0.27)
    app.blink_engine = SimpleNamespace(
        estado_anterior="cerrado",
        frames_cerrados=8,
        min_ear_actual=0.08,
        umbral_cierre=0.15,
        umbral_reapertura=0.27,
    )
    app.root = SimpleNamespace(after=Mock(return_value="timer"))
    app.game = SimpleNamespace(
        active_view="activities",
        show_training=Mock(),
        show_training_detected=Mock(),
        show_training_timeout=Mock(),
        finish_training=Mock(),
        show_training_countdown=Mock(),
    )
    app.accepting_events = False
    app.mode = "idle"
    app.closed = False
    app.camera_loop_id = None
    app.training_timer_id = None
    app.training_countdown_id = None
    app.training_detected = False
    app.last_training_selection_time = 0.0
    app.manager = None
    app.logger = SimpleNamespace(append=Mock())
    app._tick_training_countdown = Mock()
    app._schedule_camera_loop = Mock()
    profile_before = vars(app.profile).copy()
    engine_before = vars(app.blink_engine).copy()

    app.start_training()
    training_engine = app.training_blink_engine
    assert isinstance(training_engine, BlinkEngine)
    assert training_engine is not app.blink_engine
    assert training_engine.umbral_cierre == 0.15
    assert training_engine.umbral_reapertura == 0.27
    assert app.game.show_training.call_args.args == (10,)
    assert app.root.after.call_args.args[0] == 10_000

    app.mode = "training_timeout"
    app.game.active_view = "training"
    app.retry_training = Mock()
    app.return_from_training = Mock()
    assert vars(app.profile) == profile_before
    assert vars(app.blink_engine) == engine_before
    assert app.logger.append.call_count == 0


def test_preview_de_calibracion_muestra_el_frame_calibrado() -> None:
    frame = object()
    camera = SimpleNamespace(read=Mock(return_value=frame))
    on_frame = Mock()
    preview = _CalibrationCameraPreview(camera, on_frame)

    assert preview.read() is frame
    on_frame.assert_called_once_with(frame)


def test_borrar_datos_requiere_confirmacion_y_cancelar_no_borra(monkeypatch) -> None:
    class FakeWidget:
        def pack(self, **kwargs):
            return None

    class FakeDialog:
        def title(self, *_):
            return None

        def transient(self, *_):
            return None

        def grab_set(self):
            return None

        def grab_release(self):
            return None

        def protocol(self, *_):
            return None

        def destroy(self):
            return None

    dialog = FakeDialog()
    buttons = {}
    clear_callback = Mock(return_value=True)
    info_callback = Mock()
    monkeypatch.setattr(game_module.tk, "Toplevel", lambda root: dialog)
    monkeypatch.setattr(
        game_module.tk,
        "Label",
        lambda *args, **kwargs: FakeWidget(),
    )
    monkeypatch.setattr(
        game_module.tk,
        "Frame",
        lambda *args, **kwargs: FakeWidget(),
    )
    monkeypatch.setattr(
        game_module,
        "RoundedButton",
        lambda parent, text, command, **kwargs: buttons.setdefault(
            text,
            SimpleNamespace(pack=lambda **kwargs: None, command=command),
        ),
    )
    monkeypatch.setattr(game_module.messagebox, "showinfo", info_callback)

    game = ExperimentalGame.__new__(ExperimentalGame)
    game.root = object()
    game.clear_confirmation_dialog = None
    game.on_clear_data = clear_callback
    game.participant_id = "01"
    game.active_view = "activities"

    game.request_clear_data()
    assert set(buttons) == {"Cancelar", "Confirmar"}
    buttons["Cancelar"].command()
    assert clear_callback.call_count == 0
    assert info_callback.call_count == 0

    buttons.clear()
    game.request_clear_data()
    buttons["Confirmar"].command()
    clear_callback.assert_called_once_with("01")
    info_callback.assert_called_once()


def test_vaciar_calibracion_solo_vacia_json_del_participante_actual(
    tmp_path,
    monkeypatch,
) -> None:
    profile_dir = tmp_path / "profiles"
    monkeypatch.setattr(experimental_config, "PARTICIPANT_PROFILE_DIR", profile_dir)
    current_profile = experimental_config.participant_profile_path("01")
    other_profile = experimental_config.participant_profile_path("02")
    current_profile.parent.mkdir(parents=True)
    current_profile.write_text('{"calibracion":"actual"}', encoding="utf-8")
    other_contents = '{"calibracion":"otro"}'
    other_profile.write_text(other_contents, encoding="utf-8")
    csv_path = tmp_path / "pilot_results.csv"
    csv_contents = "participante,sesion\n01,s1\n"
    csv_path.write_text(csv_contents, encoding="utf-8")

    app = ExperimentalBenchmark.__new__(ExperimentalBenchmark)
    app.participant_id = "01"
    app.calibrated = True
    app.game = SimpleNamespace(
        show_home=Mock(),
        set_status=Mock(),
        show_error=Mock(),
    )
    app.profile_path = current_profile

    assert app.clear_participant_calibration("01") is True

    assert current_profile.exists()
    assert current_profile.read_text(encoding="utf-8") == ""
    assert other_profile.read_text(encoding="utf-8") == other_contents
    assert csv_path.read_text(encoding="utf-8") == csv_contents
    assert app.calibrated is False
    app.game.show_home.assert_called_once()
    app.game.set_status.assert_called_once()
    app.start_session()
    app.game.show_error.assert_called_once()


def test_borrar_calibracion_inexistente_informa_y_preserva_csv(
    tmp_path,
    monkeypatch,
) -> None:
    profile_dir = tmp_path / "profiles"
    monkeypatch.setattr(experimental_config, "PARTICIPANT_PROFILE_DIR", profile_dir)
    csv_path = tmp_path / "pilot_results.csv"
    csv_path.write_text("historico", encoding="utf-8")
    info = Mock()
    monkeypatch.setattr(
        "experimental.main_experimental.messagebox.showinfo",
        info,
    )
    app = ExperimentalBenchmark.__new__(ExperimentalBenchmark)
    app.participant_id = "01"
    app.calibrated = False
    app.game = SimpleNamespace(show_home=Mock(), set_status=Mock())

    assert app.clear_participant_calibration("01") is False

    info.assert_called_once()
    assert csv_path.read_text(encoding="utf-8") == "historico"


def test_calibracion_se_guarda_en_json_del_participante(
    tmp_path,
    monkeypatch,
) -> None:
    profile_dir = tmp_path / "profiles"
    monkeypatch.setattr(experimental_config, "PARTICIPANT_PROFILE_DIR", profile_dir)

    class FakeCalibrationUI:
        def __init__(self, **kwargs) -> None:
            self.perfil = UserProfile()
            self.kwargs = kwargs

        def iniciar(self) -> None:
            self.perfil.ear_baseline = 0.31
            self.perfil.ear_closed = 0.09
            self.perfil.umbral_cierre = 0.15
            self.perfil.umbral_reapertura = 0.25
            assert self.perfil.guardar()

    monkeypatch.setattr(
        "experimental.main_experimental.CalibrationUI",
        FakeCalibrationUI,
    )
    app = ExperimentalBenchmark.__new__(ExperimentalBenchmark)
    app.calibrating = False
    app.root = object()
    app.camera = object()
    app.detector = object()
    app.profile = UserProfile()
    app.calibrated = True
    app._open_camera = Mock()
    app._reset_blink_state = Mock()
    app._schedule_camera_loop = Mock()
    app.game = SimpleNamespace(show_calibration=Mock())
    app.mode = "idle"
    app.accepting_events = False
    app._show_camera_frame = Mock()
    app._calibration_finished = Mock()
    app._calibration_failed = Mock()

    app.start_calibration("01", "No")

    assert app.calibrated is False
    assert app.wears_glasses == "No"
    assert app.profile_path == profile_dir / "participant_01.json"
    assert app.calibration_ui.perfil is app.profile
    assert app.calibration_ui.perfil.ruta_archivo == str(app.profile_path)
    assert app.profile_path.exists()
    assert not (profile_dir / "participant_02.json").exists()


def test_metricas_usan_filas_no_excluidas_y_todas_las_activaciones_fp() -> None:
    metrics = calculate_metrics(
        [
            {"fase": "intento", "resultado": "TP",
             "activaciones": "1", "tiempo_respuesta_ms": "500"},
            {"fase": "intento", "resultado": "FN",
             "activaciones": "0", "tiempo_respuesta_ms": ""},
            {"fase": "intento", "resultado": "EXCLUIDA",
             "activaciones": "", "tiempo_respuesta_ms": ""},
            {"fase": "intento", "resultado": "INTERRUMPIDA",
             "activaciones": "", "tiempo_respuesta_ms": ""},
            {"fase": "descanso", "resultado": "FP",
             "activaciones": "3", "duracion_ms": "30000"},
            {"fase": "descanso", "resultado": "TN",
             "activaciones": "0", "duracion_ms": "30000"},
            {"fase": "descanso", "resultado": "INTERRUMPIDA",
             "activaciones": "9", "duracion_ms": "30000"},
        ]
    )

    assert metrics == {
        "sensitivity": 0.5,
        "specificity": 0.5,
        "precision": 0.5,
        "accuracy": 0.5,
        "false_positives_per_minute": 8.0,
    }
    assert calculate_metrics([]) == {
        "sensitivity": None,
        "specificity": None,
        "precision": None,
        "accuracy": None,
        "false_positives_per_minute": None,
    }


def test_csv_rechaza_encabezado_desconocido_sin_modificarlo(tmp_path) -> None:
    path = tmp_path / "pilot_results.csv"
    path.write_text("x,y\n1,2\n", encoding="utf-8")
    original = path.read_bytes()

    with pytest.raises(ValueError):
        TrialLogger(path)

    assert path.read_bytes() == original
