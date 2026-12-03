"""The single data blob passed through every check.

Units: mm, N, MPa, N*mm, degC, 1/K, g/cm^3.

Fields are tagged with metadata kind = "input" | "intermediate" | "output"
so that loaders (CSV) and reports can tell them apart. Order in the class:
inputs first, then intermediates, then outputs last.
"""
from __future__ import annotations

import math
import copy
from dataclasses import dataclass, field, fields


def _f(kind, default=0.0, unit="", factory=None):
    md = {"kind": kind, "unit": unit}
    if factory is not None:
        return field(default_factory=factory, metadata=md)
    return field(default=default, metadata=md)


def _in(default=0.0, unit="", factory=None):
    return _f("input", default, unit, factory)


def _mid(default=0.0, unit="", factory=None):
    return _f("intermediate", default, unit, factory)


def _out(default=0.0, unit="", factory=None):
    return _f("output", default, unit, factory)


@dataclass
class LugDesign:
    name: str = _in("baseline")

    # ------------------------------------------------------------------
    # INPUTS: lug / backing plate
    # ------------------------------------------------------------------
    lug_material: str = _in("Al 7075-T73")
    lug_E_mpa: float = _in(71_700.0, "MPa")
    lug_cte: float = _in(23.4e-6, "1/K")
    lug_yield_mpa: float = _in(435.0, "MPa")
    plate_thickness_mm: float = _in(4.0, "mm")
    plate_width_mm: float = _in(86.5, "mm")
    plate_height_mm: float = _in(50.0, "mm")

    # INPUTS: fixtures (bolts)
    bolt_material: str = _in("A286")
    bolt_E_mpa: float = _in(201_000.0, "MPa")
    bolt_cte: float = _in(16.5e-6, "1/K")
    bolt_yield_mpa: float = _in(590.0, "MPa")
    bolt_diameter_mm: float = _in(6.0, "mm")
    bolt_head_diameter_mm: float = _in(10.0, "mm")

    # INPUTS: lug and bolt placement 
    dist_between_lugs_mm: float = _in(1250, "mm")  # distance between the centers
    bolts_per_lug: int = _in(6)                    # number of bolts in each of the two lugs
    bolt_spacing_x_mm: float = _in(62.5, "mm")
    bolt_spacing_y_mm: float = _in(13, "mm")

    # INPUTS: spacecraft wall (not part of the design, but lives here)
    wall_material: str = _in("Carbon fiber composite sandwich w/ aluminium mesh")
    wall_E_normal_mpa: float = _in(3_313.40, "MPa")
    wall_E_in_plane_mpa: float = _in(150_000.0, "MPa")
    wall_cte_normal: float = _in(15.0e-6, "1/K")
    wall_cte_in_plane: float = _in(0.7e-6, "1/K")
    wall_yield_mpa: float = _in(240.0, "MPa")
    wall_thickness_mm: float = _in(24.0, "mm")

    # INPUTS: loads, environment, policy (applied at plate centre)
    Fx_n: float = _in(688.67, "N")      # in-plane
    Fy_n: float = _in(1000.0, "N")     # normal to wall (positive = pull-off)
    Fz_n: float = _in(1500.0, "N")     # in-plane
    Mx_nmm: float = _in(20_000.0, "N*mm")  # bending about x (out of plane)
    My_nmm: float = _in(15_000.0, "N*mm")  # bending about y (out of plane)
    Mz_nmm: float = _in(10_000.0, "N*mm")  # torsion (in plane)
    ####################
    temp_ref_k: float = _in(288.15, "K")    # 15 C "in assembly hall in Delft"
    temp_max_k: float = _in(338.15, "K")    # WP2, page 25, table 2.20: active+passive
    temp_min_k: float = _in(243.14, "K")    # WP2, page 25, table 2.20: active+passive
    # safety_factor: float = _in(1.5)

    # ------------------------------------------------------------------
    # INTERMEDIATE VALUES (filled in by the checks)
    # ------------------------------------------------------------------
    bolt_area_tensile_mm2: float = _mid(math.nan, "mm2")   # TODO effective area for axial stress checks
    lug_mass_g: float = _mid(math.nan, "g")      # TODO - can be used for scoring
    thermal_F_x_max: float = _mid(math.nan, "N")
    thermal_F_x_min: float = _mid(math.nan, "N")
    thermal_F_y_max: float = _mid(math.nan, "N")
    thermal_F_y_min: float = _mid(math.nan, "N")

    # ------------------------------------------------------------------
    # OUTPUTS (last)
    # ------------------------------------------------------------------
    # pure numbers: margins of safety, MS = allowable / (SF * applied) - 1
    # ms_bearing_lug: float = _out(0.0)
    # ms_bearing_wall: float = _out(0.0)
    # min_ms: float = _out(0.0)
    # pass/fail flags: any False -> design is rejected
    flags: dict = _out(factory=dict)
    # single figure of merit (higher is better)
    score: float = _out(0.0)

    # ------------------------------------------------------------------
    def set_flag(self, name: str, ok: bool) -> None:
        self.flags[name] = bool(ok)

    @property
    def passed(self) -> bool:
        return bool(self.flags) and all(self.flags.values())

    @property
    def failed_flags(self) -> list:
        return [k for k, v in self.flags.items() if not v]

    def variant(self, **changes) -> "LugDesign":
        """Independent copy with some inputs changed."""
        names = {f.name for f in fields(self)}
        bad = set(changes) - names
        if bad:
            raise KeyError(f"unknown field(s): {sorted(bad)}")
        d = copy.deepcopy(self)
        for k, v in changes.items():
            setattr(d, k, v)
        return d

    def report(self) -> str:
        lines = []
        for kind in ("input", "intermediate", "output"):
            lines.append(f"--- {kind.upper()} ---")
            for f in fields(self):
                if f.metadata["kind"] != kind:
                    continue
                v = getattr(self, f.name)
                if isinstance(v, float):
                    v = f"{v:.4g}"
                elif isinstance(v, list):
                    v = "[" + ", ".join(
                        f"{x:.4g}" if isinstance(x, float) else str(x) for x in v) + "]"
                unit = f.metadata["unit"]
                lines.append(f"  {f.name:24s} = {v} {unit}")
        return "\n".join(lines)
