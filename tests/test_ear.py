"""Future unit tests for the independently testable EAR calculation."""


from types import SimpleNamespace
import pytest

from core.ear import calcular_ear, calcular_ear_promedio

def crear_puntos_ojo():
    """Crea seis landmarks con EAR conocido de 0.25."""
    return [
        SimpleNamespace(x=0.0, y=0.5),
        SimpleNamespace(x=0.25, y=0.4),
        SimpleNamespace(x=0.75, y=0.4),
        SimpleNamespace(x=1.0, y=0.5),
        SimpleNamespace(x=0.75, y=0.6),
        SimpleNamespace(x=0.25, y=0.6),
    ]

def test_calcula_ear_correctamente():
    puntos = crear_puntos_ojo()

    ear = calcular_ear(puntos, 100, 100)

    assert abs(ear - 0.20) < 0.000001

def test_rechaza_menos_de_seis_puntos():
    puntos = crear_puntos_ojo()[:5]

    assert calcular_ear(puntos, 100, 100) is None

def test_rechaza_mas_de_seis_puntos():
    puntos = crear_puntos_ojo() + [
        SimpleNamespace(x=0.5, y=0.5)
    ]

    assert calcular_ear(puntos, 100, 100) is None

def test_rechaza_distancia_horizontal_cero():
    puntos = crear_puntos_ojo()

    puntos[3] = SimpleNamespace(
        x=puntos[0].x,
        y=puntos[0].y,
    )

    assert calcular_ear(puntos, 100, 100) is None

def test_calcula_ear_promedio():
    ojo_izquierdo = crear_puntos_ojo()
    ojo_derecho = crear_puntos_ojo()

    ear = calcular_ear_promedio(
        ojo_izquierdo,
        ojo_derecho,
        100,
        100,
    )

    assert abs(ear - 0.20) < 0.000001

def test_rechaza_promedio_si_un_ojo_es_invalido():
    ojo_izquierdo = crear_puntos_ojo()
    ojo_derecho = crear_puntos_ojo()[:5]

    assert calcular_ear_promedio(
        ojo_izquierdo,
        ojo_derecho,
        100,
        100,
    ) is None


@pytest.mark.parametrize(
    "x,y",
    [
        (float("nan"), 0.5),
        (float("inf"), 0.5),
        (0.5, float("-inf")),
    ],
)
def test_rechaza_coordenadas_no_finitas(x: float, y: float) -> None:
    puntos = crear_puntos_ojo()
    puntos[2] = SimpleNamespace(x=x, y=y)

    assert calcular_ear(puntos, 100, 100) is None


def test_rechaza_ear_calculado_no_finito() -> None:
    puntos = [
        SimpleNamespace(x=0.0, y=0.0),
        SimpleNamespace(x=0.0, y=1e308),
        SimpleNamespace(x=0.0, y=-1e308),
        SimpleNamespace(x=1e308, y=0.0),
        SimpleNamespace(x=1e308, y=1e308),
        SimpleNamespace(x=1e308, y=-1e308),
    ]

    assert calcular_ear(puntos, 1, 1) is None
