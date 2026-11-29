import json
import math
import os


class Calibrador:
    """Calcula y guarda los umbrales EAR de un usuario."""

    def __init__(self) -> None:
        self.ears_abiertos: list[float] = []
        self.ears_cerrados: list[float] = []
        self.ruta_archivo: str = "perfil_usuario.json"

    def agregar_abierto(self, ear: float) -> bool:
        """Agrega EAR abierto; devuelve False si la muestra es inválida."""
        if not math.isfinite(ear) or ear < 0:
            return False

        self.ears_abiertos.append(ear)
        return True

    def agregar_cerrado(self, ear: float) -> bool:
        """Agrega EAR cerrado; devuelve False si la muestra es inválida."""
        if not math.isfinite(ear) or ear < 0:
            return False

        self.ears_cerrados.append(ear)
        return True

    def calcular_umbrales(self) -> tuple[float, float]:
        """Calcula los umbrales de cierre y reapertura."""
        # Necesitamos suficientes mediciones para hacer una calibración útil.
        if len(self.ears_abiertos) < 10 or len(self.ears_cerrados) < 10:
            return 0.16, 0.28

        prom_abierto: float = sum(self.ears_abiertos) / len(self.ears_abiertos)
        prom_cerrado: float = sum(self.ears_cerrados) / len(self.ears_cerrados)

        diferencia = prom_abierto - prom_cerrado
        if diferencia < 0.05:  # Si la diferencia es muy pequeña o negativa
            print("⚠️ Calibración inválida: Los datos no son lógicos. Usando valores por defecto.")
            return 0.16, 0.28

        umbral_cierre: float = prom_cerrado + (diferencia * 0.3)
        umbral_reapertura: float = prom_cerrado + (diferencia * 0.7)

        return umbral_cierre, umbral_reapertura
