"""Práctica 3: experimentos completos de estimación y detección.

Desde la raíz: python -m experiments.practica_03 --experimento 1
Edite solo CONFIG si desea explorar otras condiciones. No necesita completar código.
"""
import argparse
import csv
import hashlib
import json
import platform
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Guarda figuras sin bloquear la ejecución ni abrir ventanas.
import matplotlib.pyplot as plt
import numpy as np
import scipy
from scipy.stats import norm

from tdi.estimation import (simulate_channel, estimate_channel, gaussian_estimate,
    decision_threshold, detect_symbols, conditional_rates, theoretical_ber)


# CONFIGURACIÓN EDITABLE. Cada experimento usa su propia semilla independiente.
CONFIG = {
    "1": {"seed": 3101, "h": 0.8, "b": 0.3, "sigmas": [0.4, 0.8],
          "pilots": [4, 16, 64, 256], "repetitions": 5000},
    "2": {"seed": 3102, "true_mean": 0.8, "true_variance": 0.04,
          "sigma": 0.6, "pilots": [4, 16, 64], "repetitions": 20000,
          "priors": {"Adecuada": [0.8, 0.04], "Poco informativa": [0.8, 4.0],
                     "Equivocada y confiada": [1.4, 0.01]}},
    "3": {"seed": 3103, "h": 0.8, "b": 0.5, "sigma": 0.6,
          "pilots": [4, 16, 128], "probabilities": [0.5, 0.8],
          "frames": 500, "data_per_frame": 1000},
    "4": {"seed": 3104, "h": 0.8, "b": 0.3, "sigmas": [0.4, 0.8],
          "alphas": [0.1, 0.01], "samples_per_class": 200000},
}


def save_table(folder, name, rows):
    """CSV con encabezados: puede abrirlo con Excel o con cualquier editor."""
    with (folder / name).open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def save_figure(fig, folder, name):
    fig.tight_layout()
    fig.savefig(folder / name, dpi=170, bbox_inches="tight")
    plt.close(fig)


def experiment_1(folder, c):
    rng = np.random.default_rng(c["seed"])
    pilots = np.tile([1.0, -1.0], max(c["pilots"]) // 2)
    # Se reutiliza el ruido normalizado para facilitar comparaciones pareadas.
    noise = rng.normal(size=(c["repetitions"], len(pilots)))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    rows = []
    for sigma in c["sigmas"]:
        selected = []
        for n in c["pilots"]:
            y = c["h"] * pilots[:n] + c["b"] + sigma * noise[:, :n]
            hh, bb, _ = estimate_channel(pilots[:n], y)
            row = dict(N=n, sigma=sigma, mean_h=float(hh.mean()),
                bias_h=float(hh.mean() - c["h"]), mse_h=float(np.mean((hh-c["h"])**2)),
                bias_b=float(bb.mean()-c["b"]), mse_b=float(np.mean((bb-c["b"])**2)),
                theory=sigma**2/n)
            rows.append(row)
            selected.append(row)
        for ax, key, title in zip(axes, ["mse_h", "mse_b"], ["Ganancia", "Desplazamiento"]):
            line, = ax.loglog(c["pilots"], [r[key] for r in selected], "o-", label=f"Medido, sigma={sigma}")
            ax.loglog(c["pilots"], [r["theory"] for r in selected], "--", color=line.get_color(), label="Referencia sigma²/N")
            ax.set(xlabel="Número de pilotos N", ylabel="MSE", title=title)
            ax.grid(True, which="both", alpha=.25)
            ax.legend(fontsize=8)
    # El fallo de identificabilidad se muestra de forma controlada.
    try:
        estimate_channel(np.ones(8), np.ones(8))
    except ValueError as exc:
        (folder / "pilotos_constantes.txt").write_text(str(exc), encoding="utf-8")
        print("Pilotos constantes:", exc)
    save_figure(fig, folder, "01_mse_pilotos.png")
    return save_table(folder, "01_estimacion.csv", rows)


def experiment_2(folder, c):
    rng = np.random.default_rng(c["seed"])
    # Aquí la ganancia CAMBIA entre realizaciones según una distribución conocida.
    h = rng.normal(c["true_mean"], np.sqrt(c["true_variance"]), c["repetitions"])
    noise = rng.normal(size=(c["repetitions"], max(c["pilots"])))
    rows = []
    for n in c["pilots"]:
        z = h + c["sigma"] * noise[:, :n].mean(axis=1)
        r = c["sigma"]**2 / n
        for name, prior in {"LS": None, **c["priors"]}.items():
            if prior is None:
                estimate, risk = z, r
            else:
                mean, variance = prior
                estimate, _ = gaussian_estimate(z, r, mean, variance)
                k = variance / (variance+r)
                risk = (1-k)**2 * (c["true_variance"] + (mean-c["true_mean"])**2) + k*k*r
            rows.append(dict(N=n, estimator=name, mse=float(np.mean((estimate-h)**2)),
                             theoretical_mse=risk, bias=float(np.mean(estimate-h))))
    fig, ax = plt.subplots(figsize=(8, 4))
    for name in ["LS", *c["priors"]]:
        selected = [r for r in rows if r["estimator"] == name]
        ax.loglog(c["pilots"], [r["mse"] for r in selected], "o-", label=name)
    ax.set(xlabel="Número de pilotos N", ylabel="MSE sobre canales y ruidos", title="Efecto de la información previa")
    ax.grid(True, which="both", alpha=.25)
    ax.legend()
    save_figure(fig, folder, "02_estimacion_bayesiana.png")
    return save_table(folder, "02_bayes.csv", rows)


def experiment_3(folder, c):
    rng = np.random.default_rng(c["seed"])
    rows = []
    max_n = max(c["pilots"])
    pilots = np.tile([1., -1.], max_n//2)
    calibration = simulate_channel(pilots, c["h"], c["b"], c["sigma"], rng)
    # Cada trama tiene su propia calibración; los datos son independientes de ella.
    pilot_noise = rng.normal(0, c["sigma"], (c["frames"], max_n))
    uniform_bits = rng.random((c["frames"], c["data_per_frame"]))
    data_noise = rng.normal(0, c["sigma"], uniform_bits.shape)
    for p in c["probabilities"]:
        symbols = np.where(uniform_bits < p, 1., -1.)
        observations = c["h"]*symbols + c["b"] + data_noise
        for n in c["pilots"]:
            hh, bb, vv = estimate_channel(pilots[:n], c["h"]*pilots[:n]+c["b"]+pilot_noise[:, :n])
            choices = [("Umbral cero", np.zeros(c["frames"]), np.ones(c["frames"])),
                ("ML calibrado", bb, hh),
                ("MAP calibrado", decision_threshold(hh, bb, vv, p), hh),
                ("MAP conocido", np.full(c["frames"], decision_threshold(c["h"], c["b"], c["sigma"]**2, p)),
                 np.full(c["frames"], c["h"]))]
            for name, threshold, direction in choices:
                errors = detect_symbols(observations, threshold[:, None], direction[:, None]) != symbols
                frame_ber = errors.mean(axis=1)
                expected = theoretical_ber(threshold, c["h"], c["b"], c["sigma"], p, direction)
                rows.append(dict(probability_plus=p, N=n, receiver=name,
                    errors=int(errors.sum()), bits=int(errors.size), ber=float(errors.mean()),
                    standard_error=float(frame_ber.std(ddof=1)/np.sqrt(c["frames"])),
                    theory_given_calibrations=float(np.mean(expected)),
                    mean_threshold=float(np.mean(threshold))))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    bar_step = 0.8 / len(c["pilots"])
    for ax, p in zip(axes, c["probabilities"]):
        for j, n in enumerate(c["pilots"]):
            selected = [r for r in rows if r["probability_plus"] == p and r["N"] == n]
            pos = np.arange(4)+(j-(len(c["pilots"])-1)/2)*bar_step
            ax.bar(pos, [r["ber"] for r in selected], width=.94*bar_step, label=f"N={n}",
                   yerr=[1.96*r["standard_error"] for r in selected], capsize=2)
        ax.set_xticks(range(4), ["Cero", "ML calib.", "MAP calib.", "MAP conocido"], rotation=18)
        ax.set(ylabel="BER", title=f"P(+1)={p}")
        ax.legend(); ax.grid(axis="y", alpha=.2)
    save_figure(fig, folder, "03_ber_receptores.png")
    # Densidades y umbrales de UNA calibración ilustrativa; las barras usan muchas.
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    z = np.linspace(c["b"]-c["h"]-3*c["sigma"], c["b"]+c["h"]+3*c["sigma"], 600)
    hh, bb, vv = estimate_channel(pilots, calibration)
    for ax, p in zip(axes, c["probabilities"]):
        ax.plot(z, norm.pdf(z, c["b"]-c["h"], c["sigma"]), label="p(y | x=-1)")
        ax.plot(z, norm.pdf(z, c["b"]+c["h"], c["sigma"]), label="p(y | x=+1)")
        for name, t, style in [("Cero", 0, ":"), ("ML calibrado", bb, "--"),
              ("MAP calibrado", decision_threshold(hh, bb, vv, p), "-."),
              ("MAP conocido", decision_threshold(c["h"], c["b"], c["sigma"]**2, p), "-")]:
            ax.axvline(t, linestyle=style, linewidth=1, label=f"{name}: {float(t):.3f}")
        ax.set(xlabel="Muestra recibida y", ylabel="Densidad", title=f"P(+1)={p}")
        ax.legend(fontsize=7)
    save_figure(fig, folder, "03_densidades_umbrales.png")
    return save_table(folder, "03_deteccion.csv", rows)


def experiment_4(folder, c):
    rng = np.random.default_rng(c["seed"])
    noise0 = rng.normal(size=c["samples_per_class"])
    noise1 = rng.normal(size=c["samples_per_class"])
    rows = []
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for sigma in c["sigmas"]:
        y0 = c["b"]-c["h"]+sigma*noise0
        y1 = c["b"]+c["h"]+sigma*noise1
        thresholds = np.linspace(c["b"]-c["h"]-5*sigma, c["b"]+c["h"]+5*sigma, 800)
        pfa, miss = conditional_rates(thresholds, c["h"], c["b"], sigma)
        line, = ax.plot(pfa, 1-miss, label=f"sigma={sigma}")
        for alpha in c["alphas"]:
            threshold = c["b"]-c["h"]+sigma*norm.isf(alpha)
            fa, om = conditional_rates(threshold, c["h"], c["b"], sigma)
            ax.scatter(fa, 1-om, color=line.get_color(), marker="o" if alpha == c["alphas"][0] else "s")
            rows.append(dict(sigma=sigma, alpha=alpha, threshold=float(threshold),
                pfa_theory=float(fa), pfa_measured=float(np.mean(y0>threshold)),
                pd_theory=float(1-om), pd_measured=float(np.mean(y1>threshold)),
                omission_theory=float(om), ber_equal_priors=float((fa+om)/2)))
    ax.plot([0, 1], [0, 1], "k:", linewidth=.8)
    ax.set(xlabel="PFA = P(decidir +1 | x=-1)", ylabel="PD = P(decidir +1 | x=+1)",
           title="ROC y puntos con PFA=0.1 y 0.01", xlim=(0, 1), ylim=(0, 1.01))
    ax.grid(alpha=.25); ax.legend()
    save_figure(fig, folder, "04_roc.png")
    return save_table(folder, "04_roc.csv", rows)


def check_environment():
    h, b, _ = estimate_channel([1, -1, 1, -1], [1.1, -.5, 1.1, -.5])
    if not np.allclose([h, b], [.8, .3]):
        raise RuntimeError("No se ha superado la comprobación LS")
    print("Entorno preparado. Python", platform.python_version(), "NumPy", np.__version__, "SciPy", scipy.__version__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experimento", choices=["1", "2", "3", "4", "todos"], default="todos")
    parser.add_argument("--comprobar", action="store_true")
    parser.add_argument("--salida", type=Path, default=Path("resultados/practica_03"))
    args = parser.parse_args()
    check_environment()
    if args.comprobar:
        return
    args.salida.mkdir(parents=True, exist_ok=True)
    selected = list(CONFIG) if args.experimento == "todos" else [args.experimento]
    for number in selected:
        c = CONFIG[number]
        folder = args.salida / ("experimento_" + number)
        folder.mkdir(exist_ok=True)
        configuration = json.dumps(c, sort_keys=True, ensure_ascii=False)
        metadata = dict(configuration=c, python=platform.python_version(), numpy=np.__version__,
                        scipy=scipy.__version__, matplotlib=matplotlib.__version__,
                        configuration_sha256=hashlib.sha256(configuration.encode()).hexdigest())
        (folder / "configuracion.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
        rows = globals()["experiment_" + number](folder, c)
        print(f"Experimento {number}: {len(rows)} filas guardadas en {folder.resolve()}")
    print("Terminado. Abra los PNG y CSV en el explorador de VS Code.")


if __name__ == "__main__":
    main()
