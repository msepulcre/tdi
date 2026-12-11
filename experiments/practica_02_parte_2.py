"""Práctica 2.2: perforado y decisiones blandas con Viterbi NumPy.

Por defecto realiza un ensayo corto de integración. --full aumenta la muestra;
la muestra y utiliza el decodificador propio contrastado con FECConv.
"""

import argparse
import csv
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sk_dsp_comm.fec_conv import FECConv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tdi.channel_coding.convolutional import (
    convolutional_decode,
    convolutional_decode_soft,
    convolutional_encode,
    convolutional_decode_unquantized,
)
from tdi.digital_link import add_awgn, bpsk_hard_demodulate, bpsk_modulate

RESULTS = ROOT / "resultados" / "practica_02"
GENERATORS = ("1011011", "1111001")
DEPTH = 35
FRAME_BITS = 600  # Múltiplo común de 4, 3 y 5; no hay truncamiento.
PATTERNS = {
    "R=2/3": ("1110", "1101"),
    "R=3/4": ("101", "110"),
    "R=5/6": ("11100", "10110"),
}
CONFIGS = ("R=1/2, sin cuantificar", "R=2/3", "R=3/4", "R=5/6", "R=1/2, dura", "R=1/2, blanda 3", "R=1/2, blanda 6")


def quantize_soft(samples: np.ndarray, quant_level: int, clip: float = 2.0) -> np.ndarray:
    """Asigna 0 a muestras negativas fuertes y 2**q-1 a positivas fuertes."""
    if clip <= 0:
        raise ValueError("clip debe ser positivo")
    levels = 2**quant_level - 1
    scaled = (np.clip(samples, -clip, clip) + clip) * levels / (2 * clip)
    return np.rint(scaled).astype(int)


def rate_for(config: str) -> float:
    if config not in PATTERNS:
        return 0.5
    p = PATTERNS[config]
    return len(p[0]) / (p[0].count("1") + p[1].count("1"))


def simulate(config: str, ebn0_db: float, max_bits: int, target_errors: int) -> tuple[int, int]:
    """Acumula errores reales; el mismo ruido se usa en dura, 3 y 6 bits."""
    total_errors = 0
    total_bits = 0
    frame = 0
    while total_errors < target_errors and total_bits < max_bits:
        # FECConv conserva trazas internas: un objeto nuevo por trama evita
        # arrastrar el estado del decodificador a la siguiente realización.
        code = FECConv(GENERATORS, Depth=DEPTH)
        rng = np.random.default_rng(20260220 + int(ebn0_db * 100) + frame)
        information = rng.integers(0, 2, FRAME_BITS, dtype=np.uint8)
        mother = convolutional_encode(information, GENERATORS)
        pattern = PATTERNS.get(config)
        transmitted = code.puncture(mother, pattern) if pattern else mother
        symbols = bpsk_modulate(np.asarray(transmitted, dtype=np.uint8))
        # La semilla idéntica produce exactamente el mismo ruido en las tres
        # variantes del código madre; así se aísla el efecto de la decisión.
        noisy = add_awgn(symbols, ebn0_db, code_rate=rate_for(config), seed=20300220 + int(ebn0_db * 100) + frame)
        if config == "R=1/2, dura":
            decoded = convolutional_decode(bpsk_hard_demodulate(noisy), GENERATORS, DEPTH)
        elif pattern or config == "R=1/2, sin cuantificar":
            soft = (noisy + 1) / 2
            if pattern:
                soft = code.depuncture(soft, pattern, erase_value=0.5)
            decoded = convolutional_decode_unquantized(soft, GENERATORS, DEPTH)
        else:
            q = 6 if config == "R=1/2, blanda 6" else 3
            soft = quantize_soft(noisy, q)
            decoded = convolutional_decode_soft(soft, GENERATORS, DEPTH, q)
        assert decoded.size == FRAME_BITS - DEPTH + 1
        total_errors += int(np.count_nonzero(decoded != information[: decoded.size]))
        total_bits += decoded.size
        frame += 1
    return total_errors, total_bits


def plot(rows: list[dict], configs: tuple[str, ...], filename: str) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    for config in configs:
        selected = [row for row in rows if row["config"] == config]
        positive = [row for row in selected if row["errors"] > 0]
        line, = ax.semilogy([row["ebn0_db"] for row in positive],
                            [row["errors"] / row["bits"] for row in positive],
                            marker="o", label=config)
        # Una cota por cero errores se marca aparte; no se une a una BER medida.
        zero = [row for row in selected if row["errors"] == 0]
        ax.scatter([row["ebn0_db"] for row in zero],
                   [3 / row["bits"] for row in zero],
                   facecolors="none", edgecolors=line.get_color(), marker="v")
    ax.set(xlabel=r"$E_b/N_0$ (dB)", ylabel="BER (triángulo: cota 95 %)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(RESULTS / filename, dpi=180)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="muestra mayor para curvas fiables")
    args = parser.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)
    grid = (0.0, 2.0, 4.0, 6.0) if args.full else (2.0, 4.0)
    max_bits = 1_000_000 if args.full else 600
    target_errors = 100 if args.full else 10
    rows = []
    for config in CONFIGS:
        for ebn0_db in grid:
            errors, bits = simulate(config, ebn0_db, max_bits, target_errors)
            row = {"config": config, "rate": rate_for(config), "ebn0_db": ebn0_db,
                   "errors": errors, "bits": bits, "ber_observed": errors / bits,
                   "upper95_if_zero": 3 / bits if errors == 0 else ""}
            rows.append(row)
            print(row, flush=True)
    with (RESULTS / "ber_parte_2.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    plot(rows, CONFIGS[:4], "ber_conv_puncturing.png")
    plot(rows, (CONFIGS[4], CONFIGS[5], CONFIGS[6]), "ber_conv_soft.png")


if __name__ == "__main__":
    main()
