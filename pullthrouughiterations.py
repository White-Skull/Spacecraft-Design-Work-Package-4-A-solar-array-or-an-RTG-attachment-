import numpy as np
from itertools import product
from fastenerdiameter import fill_designs


# ---------------- fixed inputs (PLACEHOLDERS) ----------------
Fy, Mz, Mx = 688.67, -4246.75, 1274.02
load_factor = 1.5
t1, lug_gap, distance_lugs = 0.00375, 0.031, 1.25     # [m]
sigma_y2, sigma_y3 = 503e6, 75e6                      # backplate / wall yield [Pa]

W_LIST = np.arange(30, 80.1, 2)     # candidate lug widths [mm]
W_MIN = 30.8                                 # lug width [mm]
HEAD_FAC = 1.8                          # Dfo / D2 (no effect on the shear MS)
MS_MIN = 0.0                            # raise to 0.05-0.1 for a bit more realism
T_MIN_RATIO = 0.3                       # realism: t >= 0.3*D2 (stand-in until bearing is added)
t2_list = np.arange(2.0, 9.01, 0.1) * 1e-3     # standard plate steps [m]
t3_list = np.arange(1, 3) * 12e-3


def build_coordinates(n, s, e):
    # same x-columns as your original code, with z-rows from the generator
    a = e + lug_gap/2 + t1 + distance_lugs/2
    b = distance_lugs/2 - e - lug_gap/2 - t1
    xs = np.array([-a, a, -b, b])
    zs = (np.arange(n) - (n - 1)/2) * s
    pts = np.array([[x, z] for x in xs for z in zs])
    return pts[:, 0], pts[:, 1]


def calculate_axial_loads(x, z):
    nf = len(x)
    dx, dz = x - x.mean(), z - z.mean()
    F_direct = np.full(nf, Fy / nf)
    F_moment = Mz * dx / np.sum(dx**2) + Mx * dz / np.sum(dz**2)
    return F_direct + F_moment


def pull_through(F_total, Dfi, Dfo, t, sigma_y):
    F_t = np.maximum(F_total, 0)
    tau = load_factor * F_t / (np.pi * Dfi * t)
    tau_yield = sigma_y / np.sqrt(3)
    MS = np.full(len(F_total), np.inf)
    MS[tau > 0] = tau_yield / tau[tau > 0] - 1
    return MS


def evaluate(d, t2, t3):
    n, D2, s, e = d["n"], d["D2"]*1e-3, d["s"]*1e-3, d["e"]*1e-3
    x, z = build_coordinates(n, s, e)
    F_total = calculate_axial_loads(x, z)
    Dfo = HEAD_FAC * D2
    MS_lug  = pull_through(F_total, D2, Dfo, t2, sigma_y2).min()
    MS_wall = pull_through(F_total, D2, Dfo, t3, sigma_y3).min()
    return MS_lug, MS_wall, F_total.max()


results = []
for w in W_LIST:
    if w < W_MIN:
        continue
    for d in fill_designs(w):
        for t2, t3 in product(t2_list, t3_list):
            if t2 < T_MIN_RATIO*d["D2"]*1e-3 or t3 < T_MIN_RATIO*d["D2"]*1e-3:
                continue
            MS_lug, MS_wall, Fmax = evaluate(d, t2, t3)
            if not np.isfinite(max(MS_lug, MS_wall)):
                continue
            if MS_lug >= MS_MIN and MS_wall >= MS_MIN:
                # rank: both margins as close to zero as possible, then lightest
                results.append((max(MS_lug, MS_wall), abs(MS_lug - MS_wall), MS_lug, MS_wall, d, t2, t3, Fmax))
if not results:
    print("No feasible design, widen t ranges or fastener options.")
else:
    results.sort(key=lambda r: (r[0], r[1]))
    print(" n  D2[mm]  s[mm]  e[mm]  t2[mm]  t3[mm]  MS_lug  MS_wall  mass[kg]  Fmax[N]")
    for _, _, a, b, d, t2, t3, F in results[:]:
        print(f"{d['n']:>2} {d['D2']:>7.1f} {d['s']:>6.1f} {d['e']:>6.1f} "
              f"{t2*1e3:>7.2f} {t3*1e3:>7.2f} {a:>7.3f} {b:>8.3f} {F:>8.1f}")
    _, _, a, b, d, t2, t3, F = results[0]
    print(f"\nBEST: n={d['n']} per row ({4*d['n']} total), D2={d['D2']} mm, s={d['s']:.1f} mm, "
          f"e={d['e']:.1f} mm, t2={t2*1e3:.1f} mm, t3={t3*1e3:.1f} mm, "
          f"MS_lug={a:.3f}, MS_wall={b:.3f}")
