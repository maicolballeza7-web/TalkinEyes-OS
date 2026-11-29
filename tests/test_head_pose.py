from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from core.head_pose import HeadPoseEstimator


PUNTOS_MODELO_FRENTE = np.array(
    [
        (0.0, 0.0, 0.0),
        (0.0, 63.6, -12.5),
        (-43.3, -32.7, -26.0),
        (43.3, -32.7, -26.0),
        (-28.9, 28.9, -24.1),
        (28.9, 28.9, -24.1),
    ],
    dtype=np.float64,
)


def crear_landmarks(yaw: float) -> SimpleNamespace:
    alto, ancho = 480, 640
    camara = np.array(
        [
            [ancho, 0.0, ancho / 2.0],
            [0.0, ancho, alto / 2.0],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    vector_rotacion = np.array(
        [[0.0], [np.deg2rad(yaw)], [0.0]],
        dtype=np.float64,
    )
    vector_traslacion = np.array([[0.0], [0.0], [600.0]])
    puntos_2d, _ = cv2.projectPoints(
        PUNTOS_MODELO_FRENTE,
        vector_rotacion,
        vector_traslacion,
        camara,
        np.zeros((4, 1)),
    )

    landmarks = [SimpleNamespace(x=0.5, y=0.5) for _ in range(292)]
    for indice, (x, y) in zip(
        [1, 152, 33, 263, 61, 291],
        puntos_2d.reshape(-1, 2),
    ):
        landmarks[indice] = SimpleNamespace(x=x / ancho, y=y / alto)

    return SimpleNamespace(landmark=landmarks)


@pytest.mark.parametrize(
    "yaw_esperado,frontal_esperado",
    [(0.0, True), (40.0, False)],
)
def test_estima_pose_con_referencia_sintetica(
    yaw_esperado: float,
    frontal_esperado: bool,
) -> None:
    estimador = HeadPoseEstimator()

    frontal, yaw, pitch = estimador.estimar(
        (480, 640, 3),
        crear_landmarks(yaw_esperado),
    )

    assert frontal is frontal_esperado
    assert yaw == pytest.approx(yaw_esperado, abs=0.1)
    assert pitch == pytest.approx(0.0, abs=0.1)
