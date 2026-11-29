# TalkinEyes OS

## Vision-Based Assistive Communication System

> **Observe -> Understand -> Predict -> Adapt -> Communicate**

TalkinEyes OS is the planned evolution of the TalkinEyes prototype: an
assistive communication system intended to support interaction through
computer-vision signals such as blinks and eye movements.
el sitaeemoa de dccomunicadiocn asisteidad sinrve para pero no se si sea la cosa mas f¿genia
The project addresses the need for an accessible, progressively adaptable
communication interface while keeping each technical concern independently
developable and testable. The initial repository is an architectural
foundation only; it does not claim to implement the planned vision,
calibration, intelligence, communication, or cloud capabilities.

## Architecture

The codebase is organized into modular areas:

- `core/`: computer-vision foundations.
- `calibration/`: personalized user parameters.
- `interaction/`: scanning, selection, state, and confirmation.
- `intelligence/`: context, history, prediction, and ranking.
- `communication/`: speech and priority communication abstractions.
- `cloud/`: future provider-neutral cloud integration boundaries.
- `optimization/`: future performance, ONNX, and benchmark work.
- `experimental/`: isolated research, including future Optical Flow work.
- `ui/`: presentation components kept separate from computer vision.
- `tests/`: unit-test boundaries for independently testable modules.

The minimal `main.py` is reserved for future composition and intentionally
does not contain computer-vision or application business logic.

## Development status

TalkinEyes OS is under active architectural development. Advanced
capabilities will be implemented progressively; no cloud calls, credentials,
LLM, ONNX optimization, Optical Flow, head-pose estimation, or blink detector
are enabled in this initial foundation.

Every improvement should be validated with measurable metrics appropriate to
its phase, such as detection quality, latency, interaction reliability,
resource usage, and startup time.

## Planned phases

0. Architecture
1. Vision Core
2. Personalized Calibration
3. Adaptive Interaction
4. Contextual Intelligence
5. Communication
6. Optimization
7. Experimental Vision

The repository currently covers Phase 0 only.


importante
Imagínate que tienes un cubo de Rubik frente a ti. Si lo ves de frente, ves sus cuadros cuadrados. Si lo giras, los cuadros se ven como rombos (en perspectiva).
solvePnP hace exactamente eso, pero al revés: mira los "rombos" (los puntos de tu cara en la imagen) y calcula cuánto giraste el cubo (tu cabeza) en 3 ejes:

Yaw (guiño horizontal): Mirar a la izquierda o derecha.

Pitch (cabeceo): Mirar arriba o abajo.

Roll (inclinación): Ladeas la cabeza como si te doliera el cuello.

Nuestra meta es simple: Si el Yaw o el Pitch superan los 30 grados, significa que no estás mirando a la pantalla. Entonces, pausamos los parpadeos.