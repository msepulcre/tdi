"""Tema 6. Código completo: editar CONFIG y ejecutar desde la raíz con -m.

python -m experiments.practica_04 --experimento 1 --etiqueta base
Las preguntas se entregan en el laboratorio; el código no contiene respuestas.
"""
import argparse
import csv
import hashlib
import itertools
import json
import platform
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import lfilter
from tdi.channel_equalization import (channel, decide, fir_zf,
    recursive_zf, wiener, mse_components, windows, fit_ls, adapt, dfe, mlse)


# ZONA EDITABLE. sigma_w es desviación típica; sigma_w**2 es varianza.
# h y g se escriben en orden causal: primero el coeficiente de retardo cero.
CONFIG = {
    "1": dict(seed=4101, h=[1.0, 0.8], sigma_w=0.3,
              M_values=[2, 4, 8, 16], N_data=60000, warmup=300),
    "2": dict(seed=4102, h_values=[[1.0, 0.8], [0.5, 1.0]],
              sigma_w=0.5, M=3, D_values=[0, 1, 2, 3], N_data=60000),
    "3": dict(seed=4103, a=0.8, w0=-1.2,
              x_demo=[1., -1., 1., -1., 1., -1., 1., 1., -1.],
              y_short=[0.15, -1.5], previous_symbol=0.0,
              sigma_w=0.45, N_frame=80, frames=400),
    "4": dict(seed=4104, N=6000, change_at=3000, a_before=0.8, a_after=-0.6,
              sigma_w=0.2, M=4, D=1, mu_values=[0.003, 0.03],
              input_scale=1.0, repetitions=15, smooth=150,
              freeze_at=1800, N_ls=400, N_test=30000),
}


def write_csv(folder, name, rows):
    with (folder/name).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def save(fig, folder, name):
    fig.tight_layout()
    fig.savefig(folder/name, dpi=160, bbox_inches="tight")
    plt.close(fig)


def metrics(z, d):
    errors = int(np.count_nonzero(decide(z) != d))
    return dict(mse_measured=float(np.mean((z-d)**2)), ber=errors/len(d),
                errors=errors, symbols=len(d))


def sampled(U, d):
    """Error estándar orientativo del MSE usando 100 grupos contiguos."""
    e2 = (U-d)**2
    group = np.array([a.mean() for a in np.array_split(e2, min(100, len(e2)))])
    return float(group.std(ddof=1)/np.sqrt(len(group)))


def experiment_1(folder, c):
    h = np.asarray(c["h"], float)
    if len(h) != 2 or abs(h[1]/h[0]) >= 1:
        raise ValueError("Experimento 1: canal de dos coeficientes con |h[1]/h[0]|<1")
    if not c["M_values"] or any(int(m) != m or not 1 <= m <= 200 for m in c["M_values"]):
        raise ValueError("M_values debe contener enteros entre 1 y 200")
    if c["warmup"] < max(c["M_values"])+len(h):
        raise ValueError("warmup insuficiente para las longitudes elegidas")
    rng = np.random.default_rng(c["seed"])
    x = rng.choice([-1., 1.], c["N_data"]+c["warmup"])
    y = channel(x, h, c["sigma_w"], rng)
    valid = slice(c["warmup"], None)
    d = x[valid]
    rows, responses = [], []
    # Directo, FIR truncados y recursión se evalúan sobre exactamente los mismos símbolos.
    for name, m in [("Directo", 1), *[("ZF truncado", m) for m in c["M_values"]]]:
        g = np.array([1/h[0]]) if name == "Directo" else fir_zf(h, m)
        z = lfilter(g, [1.], y)[valid]
        powers = mse_components(h, g, 0, c["sigma_w"]**2)
        response = np.convolve(h, g)
        rows.append(dict(receiver=name, M=m, **powers,
                         noise_gain=float(g@g), last_echo=float(response[-1]),
                         **metrics(z, d), mse_standard_error=sampled(z, d)))
        for k, value in enumerate(response):
            responses.append(dict(receiver=name, M=m, k=k, c=float(value)))
    zr = recursive_zf(y, h)[valid]
    noise_gain = 1/(h[0]**2 * (1-(h[1]/h[0])**2))
    rows.append(dict(receiver="ZF recursivo", M=0, gain_mismatch=0., residual_isi=0.,
        filtered_noise=c["sigma_w"]**2*noise_gain, mse_theory=c["sigma_w"]**2*noise_gain,
        noise_gain=noise_gain, last_echo=0., **metrics(zr, d),
        mse_standard_error=sampled(zr, d)))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    selected = rows[1:-1]
    positions = np.arange(len(selected))
    bottom = np.zeros(len(selected))
    for key, label in [("gain_mismatch", "Desajuste"), ("residual_isi", "ISI residual"),
                       ("filtered_noise", "Ruido filtrado")]:
        values = np.array([r[key] for r in selected])
        axes[0].bar(positions, values, bottom=bottom, label=label)
        bottom += values
    axes[0].scatter(positions, [r["mse_measured"] for r in selected], c="black", marker="x", label="MSE medido")
    axes[0].axhline(rows[-1]["mse_theory"], color="gray", ls="--", label="ZF recursivo teórico")
    axes[0].set(xticks=positions, xticklabels=[r["M"] for r in selected], xlabel="Pesos M", ylabel="MSE")
    axes[0].legend(fontsize=8)
    for m in c["M_values"]:
        response = np.convolve(h, fir_zf(h, m))
        axes[1].plot(np.arange(len(response)), response, "o-", label=f"M={m}")
    axes[1].set(xlabel="Retardo k", ylabel="c[k] = (h*g)[k]", title="Respuesta conjunta")
    axes[1].legend(fontsize=8); axes[1].grid(alpha=.25)
    save(fig, folder, "01_inversion.png")
    write_csv(folder, "01_respuesta.csv", responses)
    return write_csv(folder, "01_metricas.csv", rows)


def experiment_2(folder, c):
    M, delays = c["M"], c["D_values"]
    if not 1 <= M <= 64 or not delays or min(delays) < 0 or max(delays) > M:
        raise ValueError("Para estos canales de dos coeficientes: 1<=M<=64 y 0<=D<=M")
    rng = np.random.default_rng(c["seed"])
    guard = 128
    x = rng.choice([-1., 1.], guard+c["N_data"]+max(delays))
    noise = rng.normal(0, c["sigma_w"], len(x))
    target_indices = np.arange(guard, guard+c["N_data"])
    rows, weights = [], []
    fig, axes = plt.subplots(1, len(c["h_values"]), figsize=(11, 4), squeeze=False)
    for case, h_values in enumerate(c["h_values"]):
        h = np.asarray(h_values, float)
        if len(h) != 2 or h[0] == 0:
            raise ValueError("Este experimento compara canales de dos coeficientes con h[0] no nulo")
        y = np.convolve(x, h)[:len(x)]+noise
        for D in delays:
            g, R, p = wiener(h, M, D, c["sigma_w"]**2)
            options = [("LMMSE", g)]
            if D < M:
                options.append(("ZF truncado", fir_zf(h, M, D)))
            for name, g in options:
                # Para un mismo símbolo x[j], la salida correspondiente se produce en n=j+D.
                z = lfilter(g, [1.], y)[target_indices+D]
                d = x[target_indices]
                powers = mse_components(h, g, D, c["sigma_w"]**2)
                rows.append(dict(channel=case+1, h0=h[0], h1=h[1], receiver=name,
                    M=M, D=D, **powers, **metrics(z, d), mse_standard_error=sampled(z, d)))
                for m, value in enumerate(g):
                    weights.append(dict(channel=case+1, receiver=name, M=M, D=D,
                                        m=m, g=float(value), p_D=float(p[m])))
        ax = axes[0, case]
        for name, style in [("LMMSE", "o-"), ("ZF truncado", "s--")]:
            selected = [r for r in rows if r["channel"] == case+1 and r["receiver"] == name]
            line, = ax.plot([r["D"] for r in selected], [r["mse_theory"] for r in selected], style, label=name+" teórico")
            ax.scatter([r["D"] for r in selected], [r["mse_measured"] for r in selected],
                       marker="x", color=line.get_color())
        ax.set(title=f"h={h_values}, M={M}", xlabel="Retardo de decisión D", ylabel="MSE")
        ax.set_yscale("log")
        ax.grid(alpha=.25); ax.legend(fontsize=8)
    save(fig, folder, "02_retardo.png")
    write_csv(folder, "02_pesos.csv", weights)
    return write_csv(folder, "02_metricas.csv", rows)


def experiment_3(folder, c):
    a = c["a"]
    x_demo = np.asarray(c["x_demo"], float)
    if not np.all(np.isin(x_demo, [-1., 1.])):
        raise ValueError("x_demo solo puede contener -1 o +1")
    w = np.zeros(len(x_demo)); w[0] = c["w0"]
    y = x_demo + a*np.r_[0, x_demo[:-1]]+w
    z, decoded = dfe(y, a)
    ideal_z = y-a*np.r_[0, x_demo[:-1]]
    demo = [dict(n=n, x=x_demo[n], w=w[n], y=y[n], z_dfe=z[n],
                 decision_dfe=decoded[n], z_ideal=ideal_z[n], decision_ideal=decide(ideal_z[n]))
            for n in range(len(y))]
    write_csv(folder, "03_propagacion.csv", demo)
    # Ejemplo muy corto: enumeración de todas las secuencias y contraste con Viterbi.
    ys = np.asarray(c["y_short"], float)
    if not 1 <= len(ys) <= 8:
        raise ValueError("y_short debe contener entre 1 y 8 muestras")
    candidates = np.array(list(itertools.product([-1., 1.], repeat=len(ys))))
    predictions = candidates + a*np.column_stack([np.full(len(candidates), c["previous_symbol"]), candidates[:, :-1]])
    costs = np.sum((predictions-ys)**2, axis=1)
    vm, cost = mlse(ys, a, c["previous_symbol"])
    _, ds = dfe(ys, a, c["previous_symbol"])
    seq = [dict(sequence=" ".join(f"{v:+.0f}" for v in s), metric=float(j),
                selected_mlse=bool(np.array_equal(s, vm)), selected_dfe=bool(np.array_equal(s, ds)))
           for s, j in zip(candidates, costs)]
    if not np.isclose(cost, costs.min()):
        raise RuntimeError("Viterbi no coincide con la enumeración")
    write_csv(folder, "03_secuencias.csv", seq)
    rng = np.random.default_rng(c["seed"])
    x = rng.choice([-1., 1.], (c["frames"], c["N_frame"]))
    y = x + a*np.column_stack([np.zeros(len(x)), x[:, :-1]]) + rng.normal(0, c["sigma_w"], x.shape)
    direct = decide(y)
    dfe_decisions = np.vstack([dfe(row, a)[1] for row in y])
    mlse_decisions, _ = mlse(y, a)
    ideal = decide(y-a*np.column_stack([np.zeros(len(x)), x[:, :-1]]))
    rows = []
    for name, detected in [("Directo", direct), ("DFE", dfe_decisions),
                           ("MLSE", mlse_decisions), ("DFE ideal", ideal)]:
        errors = detected != x
        rows.append(dict(receiver=name, errors=int(errors.sum()), symbols=int(errors.size),
            ber=float(errors.mean()), frame_error_rate=float(np.any(errors, axis=1).mean())))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].step(np.arange(len(x_demo)), x_demo, where="mid", label="x[n]")
    axes[0].plot(z, "o-", label="Salida DFE")
    axes[0].plot(ideal_z, "s--", label="Realimentación ideal")
    axes[0].axhline(0, color="gray", lw=.7)
    axes[0].set(xlabel="n", ylabel="Amplitud", title="Una perturbación inicial"); axes[0].legend(fontsize=8)
    axes[1].bar([r["receiver"] for r in rows], [r["ber"] for r in rows])
    axes[1].set(ylabel="BER", title="Tramas aleatorias independientes")
    save(fig, folder, "03_realimentacion.png")
    return write_csv(folder, "03_ber.csv", rows)


def smooth(values, width):
    return np.convolve(values, np.ones(width)/width, mode="valid")


def experiment_4(folder, c):
    N, change, M, D = c["N"], c["change_at"], c["M"], c["D"]
    if not (2 <= M <= 32 and 0 <= D <= M and 2000 <= change < N-2000):
        raise ValueError("M entre 2 y 32, 0<=D<=M y al menos 2000 muestras a cada lado del cambio")
    if not 0 < c["freeze_at"] < change-600 or not M <= c["N_ls"] < c["freeze_at"]-M:
        raise ValueError("Congelar antes del intervalo de evaluación y usar suficientes pilotos LS")
    if c["input_scale"] <= 0 or c["sigma_w"] <= 0 or c["repetitions"] < 2:
        raise ValueError("Escala y ruido positivos; al menos dos repeticiones")
    s = c["input_scale"]
    h_before, h_after = s*np.array([1., c["a_before"]]), s*np.array([1., c["a_after"]])
    gb, _, _ = wiener(h_before, M, D, (s*c["sigma_w"])**2)
    ga, _, _ = wiener(h_after, M, D, (s*c["sigma_w"])**2)
    Jb = mse_components(h_before, gb, D, (s*c["sigma_w"])**2)["mse_theory"]
    Ja = mse_components(h_after, ga, D, (s*c["sigma_w"])**2)["mse_theory"]
    algorithms = [(f"LMS mu={mu:g}", mu) for mu in c["mu_values"]]
    names = [name for name, _ in algorithms] + ["LS congelado"]
    curves = {name: [] for name in names}
    history_g1 = {name: [] for name in names}
    rows = []
    for repetition in range(c["repetitions"]):
        rng = np.random.default_rng(c["seed"]+repetition)
        x = rng.choice([-1., 1.], N)
        a = np.where(np.arange(N) < change, c["a_before"], c["a_after"])
        y = s*(x + a*np.r_[0., x[:-1]]+rng.normal(0, c["sigma_w"], N))
        U, d, n = windows(y, x, M, D)
        trained = np.flatnonzero(n < c["freeze_at"])[-c["N_ls"]:]
        gf = fit_ls(U[trained], d[trained])
        # Evaluación final sobre una transmisión NUEVA del canal posterior al cambio.
        xt = rng.choice([-1., 1.], c["N_test"]+128)
        yt = channel(xt, h_after, s*c["sigma_w"], rng)
        Ut, dt, nt = windows(yt, xt, M, D)
        keep = nt >= 128
        Ut, dt = Ut[keep], dt[keep]
        for name, step in algorithms:
            g, errors, hist, divergence = adapt(U, d, step)
            curves[name].append(errors**2)
            history_g1[name].append(hist[:, 1])
            status = "ok" if divergence is None else f"divergencia n={n[divergence]}"
            if divergence is None:
                measured = metrics(Ut@g, dt)
                theory = mse_components(h_after, g, D, (s*c["sigma_w"])**2)["mse_theory"]
            else:
                measured = dict(mse_measured=np.nan, ber=np.nan, errors=0, symbols=len(dt))
                theory = np.nan
            rows.append(dict(repetition=repetition, receiver=name, status=status,
                             mse_theory=theory, **measured))
        errors_frozen = d-U@gf
        curves["LS congelado"].append(errors_frozen**2)
        history_g1["LS congelado"].append(np.full(len(n), gf[1]))
        # LS reciente utiliza los últimos N_ls pilotos del canal nuevo.
        gls = fit_ls(U[-c["N_ls"]:], d[-c["N_ls"]:])
        for name, g in [("LS congelado", gf), ("LS reciente", gls), ("Wiener nuevo", ga)]:
            rows.append(dict(repetition=repetition, receiver=name, status="ok",
                mse_theory=mse_components(h_after, g, D, (s*c["sigma_w"])**2)["mse_theory"],
                **metrics(Ut@g, dt)))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    timeline, phases, summary = [], [], []
    pre = (n >= change-600) & (n < change-200)
    post = (n >= N-600) & (n < N-200)
    for name in names:
        all_e2 = np.array(curves[name])
        all_g1 = np.array(history_g1[name])
        # No se ocultan las tiradas divergentes al promediar: a partir de ellas queda NaN.
        average = all_e2.mean(axis=0)
        g1 = all_g1.mean(axis=0)
        axes[0].semilogy(n[c["smooth"]-1:], np.maximum(smooth(average, c["smooth"]), 1e-12), label=name)
        axes[1].plot(n, g1, label=name)
        for i in range(len(n)):
            timeline.append(dict(receiver=name, n=int(n[i]), mean_error2=float(average[i]), mean_g1=float(g1[i])))
        for phase, mask in [("antes", pre), ("despues", post)]:
            value = all_e2[:, mask]
            phases.append(dict(receiver=name, phase=phase,
                n_first=int(n[mask][0]), n_last=int(n[mask][-1]),
                mse_supervised=float(value.mean()) if np.isfinite(value).all() else np.nan,
                status="ok" if np.isfinite(value).all() else "incluye divergencias"))
    for name in sorted(set(r["receiver"] for r in rows)):
        selected = [r for r in rows if r["receiver"] == name]
        ok = all(r["status"] == "ok" for r in selected)
        summary.append(dict(receiver=name, repetitions=len(selected),
            failed_repetitions=sum(r["status"] != "ok" for r in selected),
            mse_measured=float(np.mean([r["mse_measured"] for r in selected])) if ok else np.nan,
            mse_theory=float(np.mean([r["mse_theory"] for r in selected])) if ok else np.nan,
            ber=float(np.mean([r["ber"] for r in selected])) if ok else np.nan,
            symbols_per_repetition=c["N_test"]))
    axes[0].plot(n, np.where(n < change, Jb, Ja), "k--", label="Wiener estacionario")
    axes[1].plot(n, np.where(n < change, gb[1], ga[1]), "k--", label="Wiener estacionario")
    for ax in axes:
        ax.axvline(change, color="gray", ls=":")
        ax.set(xlabel="Instante de observación n")
        ax.legend(fontsize=7); ax.grid(alpha=.2)
    axes[0].set(ylabel="Error cuadrático medio suavizado", title="Seguimiento supervisado")
    axes[1].set(ylabel="g[1]", title="Segundo peso del ecualizador")
    save(fig, folder, "04_seguimiento.png")
    write_csv(folder, "04_tiempo.csv", timeline)
    write_csv(folder, "04_intervalos.csv", phases)
    write_csv(folder, "04_repeticiones.csv", rows)
    return write_csv(folder, "04_validacion.csv", summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experimento", choices=[*CONFIG, "todos"], default="todos")
    parser.add_argument("--etiqueta", default="base", help="Nombre de carpeta para conservar cada variante")
    parser.add_argument("--salida", type=Path, default=Path("resultados/practica_04"))
    parser.add_argument("--comprobar", action="store_true")
    args = parser.parse_args()
    if Path(args.etiqueta).name != args.etiqueta or args.etiqueta in ("", ".", ".."):
        parser.error("etiqueta debe ser un nombre de carpeta simple")
    assert np.allclose(fir_zf([1., .8], 2), [1., -.8])
    assert np.allclose(wiener([.5, 1.], 2, 1, .25)[0], [.625, .125])
    print("Entorno preparado. Python", platform.python_version(), "NumPy", np.__version__, "Matplotlib", matplotlib.__version__)
    if args.comprobar:
        return
    for number in (["1", "2", "3", "4"] if args.experimento == "todos" else [args.experimento]):
        c = CONFIG[number]
        folder = args.salida/args.etiqueta/("experimento_"+number)
        folder.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(c, sort_keys=True, ensure_ascii=False)
        metadata = dict(configuration=c, configuration_sha256=hashlib.sha256(serialized.encode()).hexdigest(),
            python=platform.python_version(), numpy=np.__version__, matplotlib=matplotlib.__version__)
        (folder/"configuracion.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
        rows = globals()["experiment_"+number](folder, c)
        print(f"Experimento {number}: {len(rows)} filas en {folder.resolve()}")
    print("Terminado. Abrid los PNG y CSV en VS Code. Las figuras no se abren solas.")


if __name__ == "__main__":
    main()
