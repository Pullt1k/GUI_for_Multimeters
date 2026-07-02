from datetime import datetime


def save_measurements(times, voltages, currents, resistances, filename):
    with open(filename, "w", encoding="utf-8") as f:

        f.write("MULTIMETER MEASUREMENT LOG\n")
        f.write("Generated: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "\n")
        f.write("=" * 65 + "\n")

        f.write(
            f"{'Time [s]':>10}"
            f"{'Voltage [V]':>15}"
            f"{'Current [A]':>15}"
            f"{'Resistance [Ω]':>20}\n"
        )

        f.write("-" * 65 + "\n")

        for t, v, c, r in zip(times, voltages, currents, resistances):
            f.write(
                f"{t:10.2f}"
                f"{v:15.4f}"
                f"{c:15.4f}"
                f"{r:20.4f}\n"
            )