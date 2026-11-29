import pytest

from core.confidence import ConfidenceCalculator


def test_retorna_cero_con_9_frames() -> None:
    calculadora = ConfidenceCalculator()
    assert calculadora.calcular(9, 0.08) == 0.0


def test_retorna_cero_con_12_frames() -> None:
    calculadora = ConfidenceCalculator()
    assert calculadora.calcular(12, 0.08) == 0.0


def test_calcula_confianza_con_13_frames() -> None:
    calculadora = ConfidenceCalculator()
    resultado = calculadora.calcular(13, 0.08)

    assert abs(resultado - ((13 / 15 + 0.5) / 2)) < 0.000001


def test_calcula_confianza_con_14_frames() -> None:
    calculadora = ConfidenceCalculator()
    resultado = calculadora.calcular(14, 0.08)

    assert abs(resultado - ((14 / 15 + 0.5) / 2)) < 0.000001


@pytest.mark.parametrize("ear", [-0.01, float("nan"), float("inf"), float("-inf")])
def test_retorna_cero_con_ear_invalido(ear: float) -> None:
    calculadora = ConfidenceCalculator()

    assert calculadora.calcular(15, ear) == 0.0