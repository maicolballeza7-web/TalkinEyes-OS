""" unit tests for blink detection."""

from core.blink_engine import BlinkEngine


def test_inicializa_motor_correctamente() -> None:
    motor = BlinkEngine()

    assert motor.estado_anterior == "abierto"
    assert motor.frames_cerrados == 0
    assert motor.frames_minimos == 13


def test_ojo_abierto_no_detecta_parpadeo() -> None:
    motor = BlinkEngine()

    resultado = motor.procesar(0.32)

    assert resultado is False
    assert motor.estado_anterior == "abierto"


def test_cierre_inferior_al_minimo_no_es_parpadeo() -> None:
    motor = BlinkEngine()

    for _ in range(12):
        motor.procesar(0.10)

    resultado = motor.procesar(0.32)

    assert resultado is False
    assert motor.ultimo_blink_frames == 0


def test_cierre_que_alcanza_minimo_es_parpadeo() -> None:
    motor = BlinkEngine()

    for _ in range(13):
        motor.procesar(0.10)

    resultado = motor.procesar(0.32)

    assert resultado is True
    assert motor.ultimo_blink_frames == 13
    assert motor.ultimo_blink_ear == 0.10


def test_registra_ear_minimo_del_parpadeo() -> None:
    motor = BlinkEngine()

    valores = [0.14, 0.10, 0.07] + [0.10] * 10

    for ear in valores:
        motor.procesar(ear)

    resultado = motor.procesar(0.32)

    assert resultado is True
    assert motor.ultimo_blink_ear == 0.07
