"""Solución docente 2.1: BER BPSK, Hamming y convolucional con AWGN."""

import argparse
import csv
from dataclasses import dataclass
from math import erfc, sqrt
from pathlib import Path
import sys
from time import perf_counter

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tdi.channel_coding import (
    convolutional_decode,
    convolutional_encode,
    hamming_decode,
    hamming_encode,
    hamming_parameters,
)
from tdi.digital_link import add_awgn, bpsk_hard_demodulate, bpsk_modulate


RESULTS = ROOT / "resultados" / "practica_02"
FRAME_BITS = 9_120  # Múltiplo simultáneo de 4 y 57 para ambos Hamming.
CONV_A = ("111", "101")
CONV_B = ("1011011", "1111001")
DEPTH_A = 15
DEPTH_B = 35


@dataclass(frozen=True)
class TrialResult:
    """Una estimación de BER y el tamaño real de su muestra."""

    scheme: str
    ebn0_db: float
    errors: int
    bits: int
    ber: float
    upper95_if_zero: float
    target_reached: bool


def make_seed(scheme_index: int, ebn0_db: float, frame: int) -> int:
    """Evita reutilizar la misma realización entre puntos de las curvas."""
    return 20_260_000 + 100_000 * scheme_index + 1_000 * int(ebn0_db * 10) + frame


def simulate_point(
    scheme: str,
    scheme_index: int,
    ebn0_db: float,
    target_errors: int,
    max_bits: int,
) -> TrialResult:
    """Acumula tramas hasta target_errors o el máximo de bits indicado."""
    total_errors = 0
    total_bits = 0
    frame = 0
    started = perf_counter()
    while total_errors < target_errors and total_bits < max_bits:
        # Un generador fijo y diferente por trama permite reproducir cada punto.
        rng = np.random.default_rng(make_seed(scheme_index, ebn0_db, frame))
        information = rng.integers(0, 2, FRAME_BITS, dtype=np.uint8)
        # Todas las configuraciones comparten el mismo origen de bits equiprobables.
        if scheme == "Sin código":
            encoded = information
            rate = 1.0
        elif scheme == "Hamming(7,4)":
            encoded = hamming_encode(information, parity_bits=3)
            rate = hamming_parameters(3)[2]
        elif scheme == "Hamming(63,57)":
            encoded = hamming_encode(information, parity_bits=6)
            rate = hamming_parameters(6)[2]
        elif scheme == "Convolucional A":
            encoded = convolutional_encode(information, CONV_A)
            rate = 0.5
        elif scheme == "Convolucional B":
            encoded = convolutional_encode(information, CONV_B)
            rate = 0.5
        else:
            raise ValueError(f"Esquema desconocido: {scheme}")

        # Un símbolo BPSK de energía uno representa cada bit codificado.
        symbols = bpsk_modulate(encoded)
        # La varianza usa la tasa R para mantener fijo Eb/N0 por bit informativo.
        noisy = add_awgn(symbols, ebn0_db, code_rate=rate, seed=make_seed(scheme_index + 10, ebn0_db, frame))
        hard_bits = bpsk_hard_demodulate(noisy)
        # Cada receptor devuelve los bits de información que puede decidir.
        if scheme == "Sin código":
            decoded = hard_bits
        elif scheme == "Hamming(7,4)":
            decoded = hamming_decode(hard_bits, parity_bits=3)
        elif scheme == "Hamming(63,57)":
            decoded = hamming_decode(hard_bits, parity_bits=6)
        elif scheme == "Convolucional A":
            decoded = convolutional_decode(hard_bits, CONV_A, DEPTH_A)
        else:
            decoded = convolutional_decode(hard_bits, CONV_B, DEPTH_B)
        # Viterbi decide solo el prefijo N-D+1; Hamming y BPSK devuelven N.
        compared = information[: decoded.size]
        expected_bits = FRAME_BITS
        if scheme == "Convolucional A":
            expected_bits = FRAME_BITS - DEPTH_A + 1
        elif scheme == "Convolucional B":
            expected_bits = FRAME_BITS - DEPTH_B + 1
        assert decoded.size == expected_bits
        total_errors += int(np.count_nonzero(compared != decoded))
        total_bits += decoded.size
        frame += 1
        if frame % 20 == 0:
            print(f"  {scheme}, {ebn0_db:g} dB: {total_errors} errores / {total_bits} bits, {perf_counter()-started:.1f} s", flush=True)
    # Con cero errores, 3/N es una cota superior aproximada al 95 %.
    ber = total_errors / total_bits
    upper95 = 3.0 / total_bits if total_errors == 0 else float("nan")
    print(f"{scheme:>18} Eb/N0={ebn0_db:>4g} dB: BER={ber:.6g} ({total_errors}/{total_bits}), {perf_counter()-started:.1f} s", flush=True)
    return TrialResult(scheme, ebn0_db, total_errors, total_bits, ber, upper95, total_errors >= target_errors)


def save_csv(filename: str, rows: list[TrialResult]) -> None:
    """Guarda BER, errores y tamaños de muestra para auditar las figuras."""
    with (RESULTS / filename).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("esquema", "ebn0_db", "errores", "bits_comparados", "ber", "cota95_si_cero", "objetivo_errores_alcanzado"))
        for row in rows:
            writer.writerow((row.scheme, row.ebn0_db, row.errors, row.bits, row.ber, row.upper95_if_zero, row.target_reached))


def load_previous_results() -> dict[tuple[str, float], TrialResult]:
    """Permite reanudar una simulación larga sin repetir puntos ya calculados."""
    previous = RESULTS / "ber_todos.csv"
    if not previous.exists():
        return {}
    with previous.open(newline="", encoding="utf-8") as handle:
        records = list(csv.DictReader(handle))
    return {
        (record["esquema"], float(record["ebn0_db"])): TrialResult(
            record["esquema"],
            float(record["ebn0_db"]),
            int(record["errores"]),
            int(record["bits_comparados"]),
            float(record["ber"]),
            float(record["cota95_si_cero"]),
            record["objetivo_errores_alcanzado"] == "True",
        )
        for record in records
    }


def add_curve(ax: plt.Axes, rows: list[TrialResult], label: str) -> None:
    """Dibuja BER positiva y señala ceros mediante una cota, no como BER=0."""
    selected = sorted((row for row in rows if row.scheme == label), key=lambda row: row.ebn0_db)
    positive = [row for row in selected if row.errors > 0]
    color = None
    if positive:
        line, = ax.semilogy([row.ebn0_db for row in positive], [row.ber for row in positive], marker="o", markersize=4, label=label)
        color = line.get_color()
    for row in selected:
        if row.errors == 0:
            ax.scatter(row.ebn0_db, row.upper95_if_zero, marker="v", facecolors="none", edgecolors=color or "black", s=45)


def plot_uncoded(rows: list[TrialResult], grid: np.ndarray) -> None:
    """Compara simulación y fórmula analítica de BPSK sin código."""
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    add_curve(ax, rows, "Sin código")
    fine = np.linspace(float(grid.min()), float(grid.max()), 200)
    theoretical = [0.5 * erfc(sqrt(10.0 ** (value / 10.0))) for value in fine]
    ax.semilogy(fine, theoretical, "k--", label="BPSK teórica")
    finish_plot(fig, ax, "ber_uncoded.png")


def plot_comparison(rows: list[TrialResult], names: tuple[str, ...], filename: str) -> None:
    """Representa la curva sin código y las configuraciones codificadas."""
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    for name in names:
        add_curve(ax, rows, name)
    finish_plot(fig, ax, filename)


def finish_plot(fig: plt.Figure, ax: plt.Axes, filename: str) -> None:
    """Aplica la misma presentación y anota los puntos sin errores."""
    ax.set(xlabel=r"$E_b/N_0$ (dB)", ylabel="BER")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend()
    ax.text(0.02, 0.02, "Triángulo hueco: 0 errores; cota 95 % ≈ 3/N", transform=ax.transAxes, fontsize=8)
    fig.tight_layout()
    fig.savefig(RESULTS / filename, dpi=200)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="Ensayo corto para depuración; no apto para conclusiones a BER=1e-4")
    parser.add_argument("--resume", action="store_true", help="Reutiliza puntos anteriores del CSV final")
    args = parser.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)
    grid = np.arange(0, 9 if args.quick else 10, 2 if args.quick else 1, dtype=float)
    target_errors = 20 if args.quick else 100
    max_bits = 45_000 if args.quick else 1_000_000
    schemes = ("Sin código", "Hamming(7,4)", "Hamming(63,57)", "Convolucional A", "Convolucional B")
    previous = load_previous_results() if args.resume else {}
    # Un ensayo --quick previo no basta para reanudar una corrida completa.
    previous = {
        key: row
        for key, row in previous.items()
        if row.errors >= target_errors or row.bits >= max_bits
    }
    rows = [
        previous.get((scheme, float(ebn0_db)))
        or simulate_point(scheme, index, float(ebn0_db), target_errors, max_bits)
        for index, scheme in enumerate(schemes)
        for ebn0_db in grid
    ]
    save_csv("ber_todos.csv", rows)
    uncoded = [row for row in rows if row.scheme == "Sin código"]
    block = [row for row in rows if row.scheme in schemes[:3]]
    conv = [row for row in rows if row.scheme in (schemes[0], *schemes[3:])]
    save_csv("ber_uncoded.csv", uncoded)
    save_csv("ber_block.csv", block)
    save_csv("ber_conv.csv", conv)
    plot_uncoded(uncoded, grid)
    plot_comparison(block, schemes[:3], "ber_block.png")
    plot_comparison(conv, (schemes[0], *schemes[3:]), "ber_conv.png")


if __name__ == "__main__":
    main()
