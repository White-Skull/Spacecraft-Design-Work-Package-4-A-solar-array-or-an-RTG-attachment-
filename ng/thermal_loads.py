"""Thermal bolt loads from differential expansion between lug and wall.

"""
import math
from design import LugDesign

normal_stress_safety_margin = 1.5

def normal_loads(d: LugDesign):
    E_wall_normal = d.wall_E_normal_mpa * 1e6
    E_lug = d.lug_E_mpa * 1e6
    E_b = d.bolt_E_mpa * 1e6
    Dfo = d.bolt_head_diameter_mm * 1e-3
    Dfi = d.bolt_diameter_mm * 1e-3
    t = (d.wall_thickness_mm * 1e-3) + (d.plate_thickness_mm * 1e-3)
    bolt_yield_stress = d.bolt_yield_mpa * 1e6

    A = math.pi * Dfi**2 / 4
    delta_b = t / (E_b * A)

    # assuming the entire thickness is wall, then assuming it's all lug
    delta_a_wall = 4 * t / (E_wall_normal * math.pi * (Dfo**2 - Dfi**2))
    delta_a_lug = 4 * t / (E_lug * math.pi * (Dfo**2 - Dfi**2))
    phi_wall = delta_a_wall / (delta_a_wall + delta_b)
    phi_lug = delta_a_lug / (delta_a_lug + delta_b)

    F_delta_T_wall_max = (d.wall_cte_normal - d.bolt_cte) * (d.temp_max_k - d.temp_ref_k) * E_b * A * (1 - phi_wall)
    F_delta_T_wall_min = (d.wall_cte_normal - d.bolt_cte) * (d.temp_min_k - d.temp_ref_k) * E_b * A * (1 - phi_wall)

    F_delta_T_lug_max = (d.lug_cte - d.bolt_cte) * (d.temp_max_k - d.temp_ref_k) * E_b * A * (1 - phi_lug)
    F_delta_T_lug_min = (d.lug_cte - d.bolt_cte) * (d.temp_min_k - d.temp_ref_k) * E_b * A * (1 - phi_lug)

    # Take the highest positive (tensile) stress produced by either "all wall" or "all lug" model
    # Note, we are not considering compressive stress due to geometry: if the wall contracts more than the bolt,
    # the connection will get loose but the bolt will not be stressed
    F_highest = max(F_delta_T_wall_max, F_delta_T_wall_max, F_delta_T_lug_max, F_delta_T_lug_min)
    highest_stress = F_highest/A
    bolt_stress_margin = bolt_yield_stress / highest_stress 
    passed = bolt_stress_margin >= normal_stress_safety_margin

    print(f"=== Thermal loads (normal, per bolt) ===")
    print(f"delta_b: {delta_b:.3e}")
    print(f"delta_a_wall: {delta_a_wall:.3e}")
    print(f"delta_a_lug: {delta_a_lug:.3e}")
    print(f"phi_wall: {phi_wall:.4f}")
    print(f"phi_lug: {phi_lug:.4f}")

    print(f"F_delta_T_wall_max: {F_delta_T_wall_max:.2f}")
    print(f"F_delta_T_wall_min: {F_delta_T_wall_min:.2f}")
    print(f"F_delta_T_lug_max: {F_delta_T_lug_max:.2f}")
    print(f"F_delta_T_lug_min: {F_delta_T_lug_min:.2f}")
    print(f"F_lug_highest: {F_highest:.2f}")

    print(f"highest_stress: {highest_stress:.2f} ({bolt_stress_margin:.2f}x margin) - {"PASS" if passed else "FAIL"}")
    print()

    d.set_flag("normal_bolt_stress", passed)


def in_plane_loads(d: LugDesign):
    plate_thickness = d.plate_thickness_mm * 1e-3
    plate_width = d.plate_width_mm * 1e-3
    plate_height = d.plate_height_mm * 1e-3
    E_plate = d.lug_E_mpa * 1e6

    A_vertical = plate_thickness * plate_height
    A_horizontal = plate_thickness * plate_width

    # Horizontal load is shared by 2 or more bolts (depending on design).
    # Vertical loads is always shared by 2 bots (highest or lowest row). Intermediate bolts (if any) carry no load
    F_x_max = E_plate * A_vertical * (d.wall_cte_in_plane - d.lug_cte) * (d.temp_max_k - d.temp_ref_k) / (d.bolts_per_lug / 2)
    F_x_min = E_plate * A_vertical * (d.wall_cte_in_plane - d.lug_cte) * (d.temp_min_k - d.temp_ref_k) / (d.bolts_per_lug / 2)
    F_y_max = E_plate * A_horizontal * (d.wall_cte_in_plane - d.lug_cte) * (d.temp_max_k - d.temp_ref_k) / 2
    F_y_min = E_plate * A_horizontal * (d.wall_cte_in_plane - d.lug_cte) * (d.temp_min_k - d.temp_ref_k) / 2

    print(f"=== In-plane thermal loads, per bolt ===")
    print(f"A_vertical: {A_vertical:.2e}")
    print(f"A_horizontal: {A_horizontal:.2e}")
    print(f"F_x_max: {F_x_max:.2f}")
    print(f"F_x_min: {F_x_min:.2f}")
    print(f"F_y_max: {F_y_max:.2f}")
    print(f"F_y_min: {F_y_min:.2f}")
    print()

    # save the outputs
    d.thermal_F_x_max = F_x_max
    d.thermal_F_x_min = F_x_min
    d.thermal_F_y_max = F_y_max
    d.thermal_F_y_min = F_y_min


def run(d: LugDesign):
    normal_loads(d)
    in_plane_loads(d)
    pass
