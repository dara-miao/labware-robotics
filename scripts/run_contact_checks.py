"""Run the slide, insertion, grasp, and search checks."""

from vial_bench.contact_slide import run_drag_checks, run_slide_checks
from vial_bench.grasp_lift import run_grasp_lift
from vial_bench.insert_trials import run_contact_random_inserts, run_insert_trials, run_nominal_repeats
from vial_bench.scene import load_model
from vial_bench.search_place import run_search_batch


def main() -> None:
    print("slide:")
    for row in run_slide_checks():
        print(
            f"  {row['cone']:10} heading={row['start_heading_deg']:4.0f} "
            f"error_deg={row['heading_error_deg']:+6.2f} "
            f"travel_mm={row['travel_m']*1000:.1f} "
            f"bounce_mm={row['max_bounce_m']*1000:.3f}"
        )
    drag = run_drag_checks()
    print(f"drag reference dt={drag['reference_timestep']} end_x={drag['reference_end_x_m']:.4f}")
    for row in drag["rows"]:
        print(
            f"  dt={row['timestep']} end_x={row['end_x_m']:.4f} "
            f"consistency={row['consistency_m_s']:.6f}"
        )

    model = load_model()
    repeats = run_nominal_repeats(model)
    print(
        f"repeats: seated={repeats['seated']}/{repeats['trials']} "
        f"labels={repeats['labels']} pose_delta_m={repeats['pose_delta_m']:.6f} "
        f"force={repeats['peak_force_n']:.3f} deep_mm={repeats['deepest_penetration_m']*1000:.2f}"
    )
    print("insert:")
    for row in run_insert_trials(model):
        low, high = row["wilson_95"]
        print(
            f"  sigma_mm={row['sigma_m']*1000:.0f} seated={row['seated']}/{row['trials']} "
            f"rate={row['success_rate']:.3f} wilson95=({low:.3f},{high:.3f}) "
            f"trusted={row['trusted_seats']} labels={row['labels']} "
            f"force={row['peak_force_min_n']:.3f}-{row['peak_force_max_n']:.3f}"
        )
    contact = run_contact_random_inserts(model)
    low, high = contact["wilson_95"]
    print(
        f"contact random: seated={contact['seated']}/{contact['trials']} "
        f"rate={contact['success_rate']:.3f} wilson95=({low:.3f},{high:.3f})"
    )
    print("grasp lift:")
    for row in run_grasp_lift(model):
        print(
            f"  close={row['closed_gripper']:.3f} {row['label']:8} stage={row['stage']:6} "
            f"lifted={row['lifted']} force={row['peak_force_n']:.3f} trust={row['trustworthy']}"
        )
    print("search:")
    for row in run_search_batch(model):
        print(
            f"  offset={row['place_offset']} first={row['first_label']} "
            f"held={row['first_held_inserted']} after={row['search_label']} "
            f"seated={row['search_seated']} attempts={row['search_attempts']} "
            f"trust={row['trustworthy']} deep_mm={row['deepest_penetration_m']*1000:.2f} "
            f"flags={row['flags']}"
        )


if __name__ == "__main__":
    main()
