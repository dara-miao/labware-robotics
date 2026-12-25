"""Run the bench experiments and print the labels."""

from vial_bench.experiments import run_all


def main() -> None:
    result = run_all()
    nominal = result["nominal"]
    print(f"nominal: {nominal['label']} stage={nominal['stage']} trustworthy={nominal['trustworthy']}")
    print("physics:")
    for row in result["physics"]:
        print(
            f"  {row['setting']:16} {row['label']:8} stage={row['stage']:7} "
            f"trust={row['trustworthy']} deep_mm={row['deepest_penetration_m']*1000:.2f}"
        )
    stability = result["stability"]
    print(f"stability: {stability['stable_count']} stable, {stability['unstable_count']} changed")
    for row in stability["comparisons"]:
        print(f"  offset={row['place_offset']} stable={row['stable']} labels={row['labels']}")
    print("pose noise:")
    for row in result["pose_noise"]:
        print(f"  noise_mm={row['pose_noise_m']*1000:.1f} seed={row['seed']} {row['label']} stage={row['stage']}")
    print("fixture:", result["fixture"]["counts"], "mouth_clear=", result["fixture"]["check"]["mouth_clear"])
    for row in result["fixture"]["rows"]:
        print(f"  offset={row['place_offset']} {row['label']} stage={row['stage']}")
    print("recovery:")
    for row in result["recovery"]:
        print(
            f"  offset={row['place_offset']} first={row['first_label']} "
            f"after={row['recovered_label']} seated={row['recovered_seated']}"
        )
    print("randomize:", result["randomize"]["counts"])
    sysid = result["sysid"]
    contact = sysid["contact"]
    print(
        f"sysid: matching frictions {sysid['matching_frictions']} "
        f"contact time {contact['best_timeconst']} error_mm={contact['best_error_m']*1000:.3f}"
    )
    print("observations agree:", result["observations"]["success_agrees"])
    print("sim2real:", result["sim2real"]["status"])
    print(
        "repeats:",
        result["repeats"]["changed_count"],
        "changed",
        result["repeats"]["labels_before"],
    )
    print(
        "noise floor:",
        result["noise_floor"]["nudge_m"],
        result["noise_floor"]["changed_count"],
        "changed",
        result["noise_floor"]["labels_after"],
    )
    print(
        "negative control:",
        result["negative_control"]["changed_count"],
        "changed",
        result["negative_control"]["labels_after"],
    )
    print("geometry nominal survives:", result["geometry"]["nominal_survives"])
    for row in result["geometry"]["rows"]:
        print(
            f"  {row['variant']:12} changed={row['changed_from_boxes_16']} "
            f"labels={row['labels']} holder_closed={row['holder_closed']}"
        )
    print("log:", result["log_path"])


if __name__ == "__main__":
    main()
