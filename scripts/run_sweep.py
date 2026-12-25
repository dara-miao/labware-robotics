"""Run the assumed-number sweep and print each label."""

from pathlib import Path

import mujoco

from vial_bench.sweep import run_sweep

SCENE = Path(__file__).resolve().parents[1] / "models" / "scene.xml"


def main() -> None:
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    for row in run_sweep(model):
        penetration_mm = round(row["deepest_penetration_m"] * 1000, 2)
        print(
            f"{row['kind']:14} {row['value']!s:16} {row['label']:8} "
            f"deep_mm={penetration_mm:6} flags={row['flags']}"
            + (
                f" open_mm={row['opening_min_m']*1000:.2f} closed={row['wall_closed']}"
                if "opening_min_m" in row
                else ""
            )
        )


if __name__ == "__main__":
    main()
