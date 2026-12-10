import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

GAMES = ["superpong", "spacejam", "mini-lights-out"]
BLOCK_SIZES = [2, 4, 8, 16]
WAYS = 1   # direct-mapped: isolates the effect of block size from associativity


def load_rows():
    with open("analysis/cache_results.csv") as f:
        return list(csv.DictReader(f))


def main():
    rows = load_rows()

    for game in GAMES:
        fig, ax = plt.subplots(figsize=(6, 4))
        for block_size in BLOCK_SIZES:
            sub = [r for r in rows
                   if r["game"] == game and int(r["block_size"]) == block_size
                   and int(r["ways"]) == WAYS]
            sub.sort(key=lambda r: int(r["size"]))
            sizes = [int(r["size"]) for r in sub]
            rates = [100 * float(r["miss_rate"]) for r in sub]
            ax.plot(sizes, rates, marker="o", label=f"{block_size}B blocks")

        ax.set_xscale("log", base=2)
        ax.set_xlabel("Cache size (bytes)")
        ax.set_ylabel("Miss rate (%)")
        ax.set_title(f"{game}: miss rate vs cache size (direct-mapped)")
        ax.legend(frameon=False)
        fig.tight_layout()
        out = f"analysis/cache_miss_rate_{game}.png"
        fig.savefig(out, dpi=200)
        plt.close(fig)
        print("saved", out)


if __name__ == "__main__":
    main()
