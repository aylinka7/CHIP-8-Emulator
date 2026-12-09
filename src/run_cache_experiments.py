import csv

from cache_sim import load_trace, simulate

GAMES = ["superpong", "spacejam", "mini-lights-out"]
SIZES = [16, 32, 64, 128, 256, 512]
BLOCK_SIZES = [2, 4, 8, 16]
WAYS = [1, 2, 4]
MISS_PENALTY = 40   # cycles; from the variant sheet

OUT_PATH = "analysis/cache_results.csv"


def main():
    rows = []
    for game in GAMES:
        trace = load_trace(f"analysis/traces/{game}.txt")
        for size in SIZES:
            for block_size in BLOCK_SIZES:
                for ways in WAYS:
                    if size < block_size * ways:
                        continue   # fewer than 1 set: not a valid configuration
                    hits, misses, miss_rate = simulate(trace, size, block_size, ways)
                    amat = 1 + miss_rate * MISS_PENALTY
                    rows.append({
                        "game": game,
                        "size": size,
                        "block_size": block_size,
                        "ways": ways,
                        "accesses": len(trace),
                        "hits": hits,
                        "misses": misses,
                        "miss_rate": round(miss_rate, 6),
                        "amat": round(amat, 4),
                    })
        print(f"{game}: done ({len(trace)} addresses)")

    with open(OUT_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"saved {len(rows)} rows to {OUT_PATH}")


if __name__ == "__main__":
    main()
