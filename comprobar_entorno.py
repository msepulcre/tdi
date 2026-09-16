"""Comprueba que el entorno basico de las practicas esta disponible."""

import matplotlib
import numpy
import pytest


def main() -> None:
    print("Entorno TDI preparado")
    print(f"NumPy {numpy.__version__}")
    print(f"Matplotlib {matplotlib.__version__}")
    print(f"pytest {pytest.__version__}")


if __name__ == "__main__":
    main()
