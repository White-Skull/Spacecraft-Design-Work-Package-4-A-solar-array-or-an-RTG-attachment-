"""Candidate designs defined in python. Must expose CANDIDATES."""
from design import LugDesign

BASE = LugDesign(name="baseline")  # all defaults

CANDIDATES = [
    BASE,
    BASE.variant(name="six_bolts", bolts_per_lug=6),
    BASE.variant(name="thick_plate", plate_thickness_mm=10.0),
    BASE.variant(name="small_bolts", bolt_diameter_mm=4.0, bolt_head_diameter_mm=7.0),
]
