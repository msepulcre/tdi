"""Comprueba que el entorno basico de las practicas esta disponible."""

import matplotlib
import sklearn
import joblib
import numpy
import pytest
import scipy
from sk_dsp_comm.fec_block import FECHamming
from sk_dsp_comm.fec_conv import FECConv
import PIL
import streamlit
from reedsolo import RSCodec


def main() -> None:
    print("Entorno TDI preparado")
    print(f"scikit-learn {sklearn.__version__}")
    print(f"joblib {joblib.__version__}")
    print(f"NumPy {numpy.__version__}")
    print(f"Matplotlib {matplotlib.__version__}")
    print(f"SciPy {scipy.__version__}")
    print("scikit-dsp-comm disponible")
    print("reedsolo disponible")
    print(f"Pillow {PIL.__version__}")
    print(f"Streamlit {streamlit.__version__}")
    print(f"pytest {pytest.__version__}")


if __name__ == "__main__":
    main()
