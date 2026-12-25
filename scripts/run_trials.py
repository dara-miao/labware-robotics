"""Run the default batch of place attempts and print the labels."""

from pathlib import Path

import mujoco

from vial_bench.trials import run_trials, summarize

SCENE = Path(__file__).resolve().parents[1] / "models" / "scene.xml"


def main() -> None:
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    rows = run_trials(model)
    for row in rows:
        penetration_mm = round(row["deepest_penetration_m"] * 1000, 2)
        print(
            f"{row['label']:8} offset={row['place_offset']} reason={row['reason']} "
            f"deep_mm={penetration_mm} flags={row['flags']}"
        )
    print("counts:", dict(summarize(rows)))


if __name__ == "__main__":
    main()
