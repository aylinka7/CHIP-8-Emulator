import ast
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

GAMES = ["superpong", "spacejam", "mini-lights-out"]

def read_text(path):
    raw = open(path, "rb").read()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):     # UTF-16 written by PowerShell
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


def read(game):
    text = read_text(f"analysis/{game}_results.txt")
    ic = int(re.search(r"IC = (\d+)", text).group(1))
    groups = ast.literal_eval(re.search(r"groups = (\{.*?\})", text).group(1))
    cycles = int(re.search(r"cycles = (\d+)", text).group(1))
    pipe = int(re.search(r"pipeline cycles = (\d+)", text).group(1))
    return {"ic": ic, "groups": groups, "cycles": cycles, "pipe": pipe}


data = {g: read(g) for g in GAMES}

# Chart 1: instruction mix (percent of instructions)
fig, ax = plt.subplots(figsize=(7, 4))
bottom = [0.0] * len(GAMES)
labels = {"alu": "Arithmetic/logic", "data": "Data transfer", "control": "Control"}
for key in ("alu", "data", "control"):
    vals = [100 * data[g]["groups"][key] / data[g]["ic"] for g in GAMES]
    ax.bar(GAMES, vals, bottom=bottom, label=labels[key])
    for i, v in enumerate(vals):
        ax.text(i, bottom[i] + v / 2, f"{v:.1f}%", ha="center", va="center", fontsize=9)
    bottom = [b + v for b, v in zip(bottom, vals)]
ax.set_ylabel("Share of executed instructions (%)")
ax.set_title("Instruction mix (79,200 instructions per game)")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, frameon=False)
fig.tight_layout()
fig.savefig("analysis/instruction_mix.png", dpi=200)

# Chart 2: CPI without and with the pipeline
fig, ax = plt.subplots(figsize=(7, 4))
x = range(len(GAMES))
cpi = [data[g]["cycles"] / data[g]["ic"] for g in GAMES]
pcpi = [data[g]["pipe"] / data[g]["ic"] for g in GAMES]
ax.bar([i - 0.2 for i in x], cpi, 0.4, label="Non-pipelined CPI")
ax.bar([i + 0.2 for i in x], pcpi, 0.4, label="5-stage pipeline CPI")
for i in x:
    ax.text(i - 0.2, cpi[i] + 0.03, f"{cpi[i]:.3f}", ha="center", fontsize=9)
    ax.text(i + 0.2, pcpi[i] + 0.03, f"{pcpi[i]:.3f}", ha="center", fontsize=9)
ax.set_xticks(list(x))
ax.set_xticklabels(GAMES)
ax.set_ylabel("Cycles per instruction")
ax.set_title("CPI: non-pipelined vs pipelined")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig("analysis/cpi_pipeline.png", dpi=200)

print("saved analysis/instruction_mix.png and analysis/cpi_pipeline.png")