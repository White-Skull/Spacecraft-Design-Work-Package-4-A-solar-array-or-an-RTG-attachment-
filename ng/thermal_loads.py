"""Thermal bolt loads from differential expansion between lug and wall.

"""
import math
from design import LugDesign


def normal_loads(d: LugDesign):
    E_wall_normal = d.wall_E_mpa_normal * 1e6
    E_lug = d.lug_E_mpa * 1e6
    E_b = d.bolt_E_mpa * 1e6
    Dfo = d.bolt_head_diameter_mm * 1e-3
    Dfi = d.bolt_diameter_mm * 1e-3
    t = (d.wall_thickness_mm * 1e-3) + (d.plate_thickness_mm * 1e-3)

    A_m2 = math.pi * Dfi**2 / 4
    delta_b = t / (E_b * A_m2)

    # assuming the entire thickness is wall
    delta_a_wall = 4 * t / (E_wall_normal * math.pi * (Dfo**2 - Dfi**2))
    delta_a_lug = 4 * t / (E_lug * math.pi * (Dfo**2 - Dfi**2))


    phi_wall = delta_a_wall / (delta_a_wall + delta_b)
    phi_lug = delta_a_lug / (delta_a_lug + delta_b)

    print(f"delta_b: {delta_b}")
    print(f"delta_a_wall: {delta_a_wall}")
    print(f"delta_a_lug: {delta_a_lug}")
    print(f"phi_wall: {phi_wall}")
    print(f"phi_lug: {phi_lug}")


def run(d: LugDesign):
    normal_loads(d)
    pass
