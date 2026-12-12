"""Comprueba que el entorno basico de las practicas esta disponible."""

import matplotlib
import sklearn
import joblib
import numpy
import pytest
import scipy
import sk_dsp_comm
import PIL
import streamlit
import reedsolo


def main() -> None:
    print("Entorno TDI preparado")
    print(f"scikit-learn {sklearn.__version__}")
    print(f"joblib {joblib.__version__}")
    print(f"NumPy {numpy.__version__}")
    print(f"Matplotlib {matplotlib.__version__}")
    print(f"SciPy {scipy.__version__}")
    print("scikit-dsp-comm disponible")
    print("reedsolo disponible" if hasattr(reedsolo, "RSCodec") else "No se encontró RSCodec")
    print(f"Pillow {PIL.__version__}")
    print(f"Streamlit {streamlit.__version__}")
    print(f"pytest {pytest.__version__}")


if __name__ == "__main__":
    main()
