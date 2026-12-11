"""Homogene HEOS-Isotherme zwischen den beiden Sättigungsvolumina."""
import argparse

import CoolProp
import CoolProp.CoolProp as CP
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq


# Konfiguration beider Teilplots
STOFF = "nitrogen"        # CoolProp-Name eines Reinstoffs
TEMPERATUR_K = 98.644   # Zwischen Tripeltemperatur und kritischer Temperatur
STUETZSTELLEN = 500000   # Anzahl der Molvolumina zwischen Siede- und Taupunkt


def plot_isotherm(T, points, stoff=STOFF):
    sat = CP.AbstractState("HEOS", stoff)
    if not sat.Ttriple() < T < sat.T_critical():
        raise ValueError(f"T muss zwischen {sat.Ttriple():.5f} und {sat.T_critical():.5f} K liegen.")
    sat.update(CP.QT_INPUTS, 0, T)
    vl = 1e6 / sat.rhomolar()  # cm³/mol
    ps = sat.p() / 1e6
    sat.update(CP.QT_INPUTS, 1, T)
    vg = 1e6 / sat.rhomolar()

    eos = CP.AbstractState("HEOS", stoff)
    eos.specify_phase(CP.iphase_gas)  # Derselbe homogene Aufruf wie im instabilen Viewer-Layer

    def evaluate(v):
        eos.update(CP.DmolarT_INPUTS, 1e6 / v, T)
        return eos.p() / 1e6, eos.first_partial_deriv(CP.iP, CP.iDmolar, CP.iT)

    v = np.geomspace(vl, vg, points)
    p, slope = np.full((2, points), np.nan)
    for i, volume in enumerate(v):
        try:
            p[i], slope[i] = evaluate(volume)
        except ValueError:
            pass  # Lücken sichtbar lassen
    valid = np.isfinite(p) & np.isfinite(slope)
    p[~valid] = slope[~valid] = np.nan
    roots = list(v[valid & (slope == 0)])
    for i in np.flatnonzero(valid[:-1] & valid[1:] & (np.sign(slope[:-1]) * np.sign(slope[1:]) < 0)):
        roots.append(brentq(lambda x: evaluate(x)[1], v[i], v[i+1]))
    roots.sort()
    print(f"CoolProp {CoolProp.__version__}, T = {T:g} K | ungültige Punkte: {sum(~valid)}/{points}")
    print("Stationäre Stellen (aufsteigendes Molvolumen):")
    for r in roots:
        print(f"  v = {r:.7g} cm³/mol, p = {evaluate(r)[0]:.7g} MPa")
    if not roots:
        print("Keine Nullstelle im abgetasteten Raster erkannt.")

    fig, (ax, deriv) = plt.subplots(2, 1, sharex=True, figsize=(9, 7), layout="constrained")
    fig.suptitle(f"{stoff} · homogene HEOS-Isotherme bei {T:g} K · {points} Stützstellen")
    ax.plot(v, p, label="Homogener HEOS-Druck", color="tab:blue")
    ax.axhline(ps, color="0.45", ls="--", label="Zweiphasengleichgewicht")
    ax.scatter([vl, vg], [ps, ps], color="black", label="Siede- und Taupunkt", zorder=4)
    if len(roots) >= 2 and valid.all() and slope[0] > 0 and slope[-1] > 0:
        left, right = roots[0], roots[-1]
        pl, pg = evaluate(left)[0], evaluate(right)[0]
        ok = (v > left) & (v < right) & (slope < 0) & (p >= pl) & (p <= pg)
        ax.plot(v, np.where(ok, p, np.nan), color="tab:green", lw=3,
                label="Erfüllt Steigungs- und Druckkriterium des Viewers")
    deriv.plot(v, slope, color="tab:blue")
    deriv.axhline(0, color="black", lw=1)
    if roots:
        deriv.scatter(roots, np.zeros(len(roots)), color="tab:red", zorder=5, label="Nullstelle")
        ax.scatter(roots, [evaluate(r)[0] for r in roots], color="tab:red", zorder=5)
        deriv.legend()
    ax.set_ylabel("Druck p [MPa]")
    deriv.set_ylabel("Isotherme Ableitung dp/dρₘ [J/mol]")
    deriv.set_xlabel("Molvolumen v [cm³/mol]")
    ax.legend()
    for a, threshold in [(ax, 1), (deriv, 100)]:
        a.set_xscale("log")
        a.set_yscale("symlog", linthresh=threshold)
        a.grid(True, alpha=0.22)
    return fig


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--T", type=float, default=TEMPERATUR_K, help="Temperatur in Kelvin")
    parser.add_argument("--punkte", type=int, default=STUETZSTELLEN)
    args = parser.parse_args()
    if args.punkte < 3:
        parser.error("--punkte muss mindestens 3 sein")
    plot_isotherm(args.T, args.punkte)
    plt.show()
