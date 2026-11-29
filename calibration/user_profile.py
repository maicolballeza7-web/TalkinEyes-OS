
"""
user_profile.py
---------------
Representa el perfil de calibración personalizada de un usuario.
Sabe cómo guardarse y cargarse desde un archivo JSON.
"""

import json
import math
import os


# Raíz del proyecto TalkinEyes.
BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

# Única ubicación del perfil.
RUTA_PERFIL = os.path.join(BASE_DIR, "perfil_usuario.json")


class UserProfile:
    """Guarda los parámetros de calibración de un usuario específico."""

    def __init__(self, ruta_archivo: str = RUTA_PERFIL) -> None:
        self.ruta_archivo = ruta_archivo

        self.ear_baseline: float = 0.28
        self.ear_closed: float = 0.10
        self.umbral_cierre: float = 0.16
        self.umbral_reapertura: float = 0.28

    def guardar(self) -> bool:
        """Guarda o sobrescribe el perfil existente."""
        datos: dict[str, float] = {
            "ear_baseline": self.ear_baseline,
            "ear_closed": self.ear_closed,
            "umbral_cierre": self.umbral_cierre,
            "umbral_reapertura": self.umbral_reapertura,
        }

        try:
            with open(self.ruta_archivo, "w", encoding="utf-8") as archivo:
                json.dump(datos, archivo, indent=4)
            return True

        except OSError as error:
            print(f"Error al guardar perfil: {error}")
            return False

    def cargar(self) -> bool:
        """Carga el perfil y valida sus parámetros."""

        if not os.path.exists(self.ruta_archivo):
            return False

        try:
            with open(self.ruta_archivo, "r", encoding="utf-8") as archivo:
                datos = json.load(archivo)

            claves = [
                "ear_baseline",
                "ear_closed",
                "umbral_cierre",
                "umbral_reapertura",
            ]

            for key in claves:
                valor = datos.get(key)

                if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                    print(f"⚠️ Dato corrupto en JSON: {key}.")
                    return False

                if not math.isfinite(valor) or valor < 0:
                    print(f"⚠️ Dato fuera de rango en JSON: {key}.")
                    return False

            nuevo_baseline = float(datos["ear_baseline"])
            nuevo_cerrado = float(datos["ear_closed"])
            nuevo_cierre = float(datos["umbral_cierre"])
            nuevo_reapertura = float(datos["umbral_reapertura"])

            if nuevo_cierre >= nuevo_reapertura:
                print("⚠️ Umbrales invertidos en JSON.")
                return False

            self.ear_baseline = nuevo_baseline
            self.ear_closed = nuevo_cerrado
            self.umbral_cierre = nuevo_cierre
            self.umbral_reapertura = nuevo_reapertura

            return True

        except (OSError, json.JSONDecodeError, TypeError) as error:
            print(f"⚠️ Error al leer JSON: {error}")
            return False