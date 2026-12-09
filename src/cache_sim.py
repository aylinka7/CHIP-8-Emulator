import argparse
import sys


class Cache:
    def __init__(self, size, block_size, ways):
        self.block_size = block_size
        self.ways = ways
        self.num_sets = size // (block_size * ways)
        # each set is a list of tags, ordered oldest (front) to newest (back)
        self.sets = [[] for _ in range(self.num_sets)]

    def access(self, addr):
        block = addr // self.block_size
        set_index = block % self.num_sets
        tag = block // self.num_sets
        line = self.sets[set_index]

        if tag in line:
            line.remove(tag)       # LRU: move to the most-recently-used end
            line.append(tag)
            return True            # hit

        if len(line) >= self.ways:
            line.pop(0)             # evict the least-recently-used tag
        line.append(tag)
        return False                # miss


def simulate(trace, size, block_size, ways):
    cache = Cache(size, block_size, ways)
    hits = 0
    for addr in trace:
        if cache.access(addr):
            hits += 1
    accesses = len(trace)
    misses = accesses - hits
    miss_rate = misses / accesses if accesses else 0.0
    return hits, misses, miss_rate


def load_trace(path):
    with open(path) as f:
        return [int(line.strip(), 16) for line in f if line.strip()]


def self_test():
    # direct-mapped (ways=1), 4 sets of 4 bytes each (size=16, block_size=4)
    trace = [0, 4, 8, 12, 0, 4, 8, 12]
    hits, misses, miss_rate = simulate(trace, size=16, block_size=4, ways=1)
    assert (hits, misses) == (4, 4), f"direct-mapped repeat: got {hits, misses}"

    # same set (block 0 and block 4 both map to set 0), ways=1: always conflicts
    trace = [0, 16, 0, 16, 0, 16]
    hits, misses, miss_rate = simulate(trace, size=16, block_size=4, ways=1)
    assert (hits, misses) == (0, 6), f"conflict miss: got {hits, misses}"

    # same conflicting addresses, but ways=2: both tags fit, so repeats hit
    trace = [0, 16, 0, 16, 0, 16]
    hits, misses, miss_rate = simulate(trace, size=32, block_size=4, ways=2)
    assert (hits, misses) == (4, 2), f"2-way associativity: got {hits, misses}"

    # LRU eviction: with ways=2, a third distinct tag evicts the oldest
    trace = [0, 16, 32, 0]   # 0 and 16 fill the 2 ways, 32 evicts 0 (oldest), final 0 misses
    hits, misses, miss_rate = simulate(trace, size=32, block_size=4, ways=2)
    assert (hits, misses) == (0, 4), f"LRU eviction: got {hits, misses}"

    print("self-test: all 4 hand-made traces behaved as expected (PASS)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("trace", nargs="?", help="trace file, one hex address per line")
    parser.add_argument("--size", type=int, default=256, help="cache size in bytes")
    parser.add_argument("--block-size", type=int, default=8, help="block size in bytes")
    parser.add_argument("--ways", type=int, default=2, help="associativity")
    args = parser.parse_args()

    if args.trace is None:
        self_test()
        return

    trace = load_trace(args.trace)
    hits, misses, miss_rate = simulate(trace, args.size, args.block_size, args.ways)
    print(f"accesses={len(trace)} hits={hits} misses={misses} miss_rate={miss_rate:.4f}")


if __name__ == "__main__":
    main()
