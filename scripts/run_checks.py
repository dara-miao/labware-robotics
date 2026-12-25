"""Check the rack and holder openings and the contacts in the nominal pick."""

from pathlib import Path

import mujoco

from vial_bench.checks import check_holder, check_rack, guard_pick

SCENE = Path(__file__).resolve().parents[1] / "models" / "scene.xml"


def main() -> None:
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    _print_opening("holder", check_holder(model))
    _print_opening("rack", check_rack(model))
    guard = guard_pick(model)
    print("pick:", guard["label"])
    print(
        "deepest penetration mm:",
        round(guard["deepest_penetration_m"] * 1000, 3),
        guard["deepest_pair"],
    )
    print("foreign contacts:", guard["foreign_contacts"])
    print("peak force N:", round(guard["peak_force_n"], 3), guard["peak_force_pair"])
    print("energy gain:", round(guard["energy_gain"], 5))
    print("flags:", guard["flags"])


def _print_opening(name: str, opening: dict) -> None:
    print(
        f"{name} opening mm:",
        round(opening["opening_min_m"] * 1000, 3),
        "to",
        round(opening["opening_max_m"] * 1000, 3),
    )
    print(f"{name} body clearance mm:", round(opening["body_clearance_m"] * 1000, 3))
    print(f"{name} hole clear:", opening["hole_clear"])
    print(f"{name} wall closed:", opening["wall_closed"], opening["wall_gaps"])


if __name__ == "__main__":
    main()
