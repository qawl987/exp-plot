import argparse
import os
import re
import sys

import matplotlib.pyplot as plt


def parse_iperf_log(filename):
    """Parse iperf3 receiver interval rows.

    Returns a list of dictionaries with time, bitrate in Mbps, jitter in ms,
    and packet loss percentage.
    """
    data = []
    pattern = re.compile(
        r"\[\s*\d+\]\s+(\d+\.\d+)-(\d+\.\d+)\s+sec\s+.*?\s+"
        r"(\d+\.?\d*)\s+([KM]bits/sec)\s+(\d+\.?\d*)\s+ms\s+"
        r"\d+/\d+\s+\((\d+(?:\.\d+)?)%\)"
    )

    try:
        with open(filename, "r", encoding="utf-8", errors="ignore") as handle:
            for line in handle:
                if "receiver" in line:
                    continue
                match = pattern.search(line)
                if not match:
                    continue

                bitrate = float(match.group(3))
                if match.group(4) == "Kbits/sec":
                    bitrate /= 1000.0

                data.append(
                    {
                        "time": float(match.group(2)),
                        "bitrate": bitrate,
                        "jitter": float(match.group(5)),
                        "loss": float(match.group(6)),
                    }
                )
    except FileNotFoundError:
        print(f"Error: File {filename} not found.")
        sys.exit(1)

    return data


def configure_matplotlib():
    """Set figure defaults for readability after ACM single-column scaling."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 14,
            "axes.titlesize": 15,
            "axes.labelsize": 14,
            "xtick.labelsize": 12,
            "ytick.labelsize": 12,
            "legend.fontsize": 12,
            "axes.linewidth": 1.1,
            "lines.linewidth": 2.5,
            "savefig.dpi": 600,
        }
    )


def plot_data(files_config, title=None, output_file=None, show=False):
    configure_matplotlib()

    # This aspect ratio is intentionally compact: it remains readable when the
    # image is scaled to one ACM conference column.
    fig, (ax1, ax2, ax3) = plt.subplots(
        3,
        1,
        figsize=(7.2, 6.2),
        sharex=True,
        constrained_layout=True,
    )

    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]

    for idx, config in enumerate(files_config):
        data = parse_iperf_log(config["file"])
        if not data:
            print(f"Warning: no parsed interval data in {config['file']}")
            continue

        offset = config["offset"]
        label = config["label"]
        color = colors[idx % len(colors)]

        t = [row["time"] + offset for row in data]
        bitrate = [row["bitrate"] for row in data]
        loss = [row["loss"] for row in data]
        jitter = [row["jitter"] for row in data]

        ax1.plot(t, bitrate, label=label, color=color, linewidth=2.8, marker=".", markersize=6)
        ax2.plot(t, loss, label=label, color=color, linewidth=2.5, linestyle="--")
        ax3.plot(t, jitter, label=label, color=color, linewidth=2.5)

    ax1.set_title("Throughput")
    ax1.set_ylabel("Mbps")
    ax1.grid(True, linestyle="--", alpha=0.45)
    ax1.legend(loc="upper right", frameon=True)

    ax2.set_title("Packet Loss")
    ax2.set_ylabel("Loss (%)")
    ax2.set_ylim(-1, 105)
    ax2.grid(True, linestyle="--", alpha=0.45)

    ax3.set_title("Jitter")
    ax3.set_ylabel("ms")
    ax3.set_xlabel("Time (s)")
    ax3.grid(True, linestyle="--", alpha=0.45)

    if title:
        fig.suptitle(title, fontsize=15, fontweight="bold")

    if output_file is None:
        output_file = os.path.join("..", "image", "iperf_plot_new.png")

    os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
    fig.savefig(output_file, bbox_inches="tight", pad_inches=0.03)
    print(f"Saved plot: {output_file}")

    if show:
        plt.show()
    else:
        plt.close(fig)


def parse_input_arg(item):
    parts = item.split(":")
    if len(parts) == 1:
        return {"file": parts[0], "offset": 0.0, "label": os.path.basename(parts[0])}
    if len(parts) == 2:
        return {"file": parts[0], "offset": float(parts[1]), "label": os.path.basename(parts[0])}
    return {"file": parts[0], "offset": float(parts[1]), "label": parts[2]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Plot readable iperf3 throughput, packet loss, and jitter figures."
    )
    parser.add_argument(
        "inputs",
        metavar="file:offset:label",
        type=str,
        nargs="+",
        help="Input format: filename.log:OFFSET_SECONDS:LABEL_NAME, for example embb.log:0:eMBB",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Output image path. Default: ../image/iperf_plot_new.png",
    )
    parser.add_argument(
        "--title",
        default=None,
        help="Optional figure title. Omit this for the cleanest paper figure.",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Show the plot window after saving.",
    )

    args = parser.parse_args()

    try:
        parsed_configs = [parse_input_arg(item) for item in args.inputs]
    except ValueError as exc:
        print(f"Error parsing input argument: {exc}")
        print("Use format file:offset:label")
        sys.exit(1)

    print(f"Plotting {len(parsed_configs)} files...")
    plot_data(parsed_configs, title=args.title, output_file=args.output, show=args.show)
