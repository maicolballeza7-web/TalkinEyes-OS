"""Future unit tests for personal calibration behavior."""


import json
import os
import tempfile

import pytest

from calibration.calibration import Calibrador
from calibration.user_profile import UserProfile


# ==============================
# TESTS: CALIBRADOR
# ==============================

def test_agrega_mediciones_correctamente() -> None:
    calibrador = Calibrador()

    assert calibrador.agregar_abierto(0.30) is True
    assert calibrador.agregar_cerrado(0.10) is True

    assert len(calibrador.ears_abiertos) == 1
    assert len(calibrador.ears_cerrados) == 1


@pytest.mark.parametrize("ear", [-0.01, float("nan"), float("inf"), float("-inf")])
def test_ignora_muestras_invalidas(ear: float) -> None:
    calibrador = Calibrador()

    assert calibrador.agregar_abierto(ear) is False
    assert calibrador.agregar_cerrado(ear) is False
    assert calibrador.ears_abiertos == []
    assert calibrador.ears_cerrados == []


def test_devuelve_valores_default_con_mediciones_insuficientes() -> None:
    calibrador = Calibrador()

    calibrador.agregar_abierto(0.30)
    calibrador.agregar_cerrado(0.10)

    assert calibrador.calcular_umbrales() == (0.16, 0.28)


def test_calcula_umbrales_correctamente() -> None:
    calibrador = Calibrador()

    for _ in range(10):
        calibrador.agregar_abierto(0.30)
        calibrador.agregar_cerrado(0.10)

    cierre, reapertura = calibrador.calcular_umbrales()

    assert abs(cierre - 0.16) < 0.000001
    assert abs(reapertura - 0.24) < 0.000001


def test_rechaza_mediciones_con_diferencia_insuficiente() -> None:
    calibrador = Calibrador()

    for _ in range(10):
        calibrador.agregar_abierto(0.20)
        calibrador.agregar_cerrado(0.18)

    assert calibrador.calcular_umbrales() == (0.16, 0.28)


# ==============================
# TESTS: USER PROFILE
# ==============================

def test_inicializa_perfil_con_valores_default() -> None:
    perfil = UserProfile()

    assert perfil.ear_baseline == 0.28
    assert perfil.ear_closed == 0.10
    assert perfil.umbral_cierre == 0.16
    assert perfil.umbral_reapertura == 0.28


def test_guarda_y_carga_perfil_correctamente() -> None:
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = os.path.join(carpeta, "perfil_test.json")

        perfil = UserProfile(ruta)
        perfil.ear_baseline = 0.32
        perfil.ear_closed = 0.08
        perfil.umbral_cierre = 0.15
        perfil.umbral_reapertura = 0.25

        assert perfil.guardar() is True

        nuevo_perfil = UserProfile(ruta)

        assert nuevo_perfil.cargar() is True
        assert nuevo_perfil.ear_baseline == 0.32
        assert nuevo_perfil.ear_closed == 0.08
        assert nuevo_perfil.umbral_cierre == 0.15
        assert nuevo_perfil.umbral_reapertura == 0.25


def test_rechaza_umbrales_invertidos() -> None:
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = os.path.join(carpeta, "perfil_test.json")

        datos = {
            "ear_baseline": 0.30,
            "ear_closed": 0.10,
            "umbral_cierre": 0.28,
            "umbral_reapertura": 0.16,
        }

        with open(ruta, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo)

        perfil = UserProfile(ruta)

        assert perfil.cargar() is False


@pytest.mark.parametrize(
    "campo",
    ["ear_baseline", "ear_closed", "umbral_cierre", "umbral_reapertura"],
)
@pytest.mark.parametrize(
    "valor_invalido",
    [-0.01, float("nan"), float("inf"), float("-inf")],
)
def test_rechaza_perfil_invalido_sin_modificarlo(
    campo: str,
    valor_invalido: float,
) -> None:
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = os.path.join(carpeta, "perfil_test.json")
        datos = {
            "ear_baseline": 0.30,
            "ear_closed": 0.10,
            "umbral_cierre": 0.16,
            "umbral_reapertura": 0.28,
        }
        datos[campo] = valor_invalido

        with open(ruta, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo)

        perfil = UserProfile(ruta)
        valores_anteriores = (
            perfil.ear_baseline,
            perfil.ear_closed,
            perfil.umbral_cierre,
            perfil.umbral_reapertura,
        )

        assert perfil.cargar() is False
        assert (
            perfil.ear_baseline,
            perfil.ear_closed,
            perfil.umbral_cierre,
            perfil.umbral_reapertura,
        ) == valores_anteriores
