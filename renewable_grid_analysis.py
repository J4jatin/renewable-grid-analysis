"""
Renewable Energy Integration & Security of Supply Analysis
==========================================================
A techno-economic analysis of increasing renewable penetration in a
power network using pandapower — inspired by the VerSEAS research project
at TU Dresden Chair of Energy Economics (Prof. Möst).

Analyzes: load flow, voltage stability, network losses, and security of
supply metrics under 0%, 30%, 60%, and 100% renewable penetration scenarios.

Author: Jattin Shah — MSc Applied AI, TU Dresden
"""

import pandapower as pp
import pandapower.networks as pn
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import os, warnings
warnings.filterwarnings('ignore')

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

# ─────────────────────────────────────────────────────────────
# 1. BUILD BASE NETWORK (IEEE 9-bus test system)
# ─────────────────────────────────────────────────────────────
def build_base_network():
    """
    IEEE 9-bus test system — a standard benchmark for power system studies.
    3 generators, 3 loads, 9 buses, 9 lines.
    """
    net = pp.create_empty_network(name="VerSEAS-inspired Grid")

    # Buses (voltage level 345 kV transmission)
    b = {}
    for i in range(1, 10):
        b[i] = pp.create_bus(net, vn_kv=345, name=f"Bus {i}")

    # External grid (slack bus — represents rest of European grid)
    pp.create_ext_grid(net, bus=b[1], vm_pu=1.04, name="European Grid Connection")

    # Conventional generators (coal/gas — to be replaced by renewables)
    pp.create_gen(net, bus=b[2], p_mw=163, vm_pu=1.025, name="Conv_Gen_2 (Gas)")
    pp.create_gen(net, bus=b[3], p_mw=85,  vm_pu=1.025, name="Conv_Gen_3 (Coal)")

    # Loads
    pp.create_load(net, bus=b[5], p_mw=125, q_mvar=50,  name="Industrial Load")
    pp.create_load(net, bus=b[6], p_mw=90,  q_mvar=30,  name="Commercial Load")
    pp.create_load(net, bus=b[8], p_mw=100, q_mvar=35,  name="Residential Load")

    # Transmission lines (IEEE 9-bus standard parameters)
    lines = [
        (b[1], b[4], 0.0, 0.0576, 0.0),
        (b[4], b[5], 0.017, 0.092, 0.158),
        (b[5], b[6], 0.039, 0.17,  0.358),
        (b[3], b[6], 0.0,  0.0586, 0.0),
        (b[6], b[7], 0.0119, 0.1008, 0.209),
        (b[7], b[8], 0.0085, 0.072,  0.149),
        (b[8], b[2], 0.0,   0.0625, 0.0),
        (b[8], b[9], 0.032, 0.161,  0.306),
        (b[9], b[4], 0.01,  0.085,  0.176),
    ]
    for (fb, tb, r, x, c) in lines:
        pp.create_line_from_parameters(net, from_bus=fb, to_bus=tb,
            length_km=1, r_ohm_per_km=r*100, x_ohm_per_km=x*100,
            c_nf_per_km=c*10, max_i_ka=0.9)

    return net, b

# ─────────────────────────────────────────────────────────────
# 2. SCENARIO BUILDER
# ─────────────────────────────────────────────────────────────
def build_scenario(net_base, b, renewable_share: float):
    """
    Replace conventional generation with renewables proportionally.
    Adds solar PV (bus 5) and wind (bus 7) generators.
    renewable_share: 0.0 = 0% renewables, 1.0 = 100% renewables
    """
    import copy
    net = copy.deepcopy(net_base)

    total_conv = 163 + 85  # MW — total conventional capacity
    renewable_mw = total_conv * renewable_share

    # Scale down conventional generators
    net.gen.loc[net.gen.name == "Conv_Gen_2 (Gas)",  "p_mw"] = 163 * (1 - renewable_share)
    net.gen.loc[net.gen.name == "Conv_Gen_3 (Coal)", "p_mw"] = 85  * (1 - renewable_share)

    # Add solar PV (bus 5 — near industrial load)
    solar_mw = renewable_mw * 0.55  # 55% solar
    if solar_mw > 0.1:
        pp.create_sgen(net, bus=b[5], p_mw=solar_mw, q_mvar=0,
                       name="Solar PV Farm", type="PV")

    # Add wind (bus 7 — transmission node)
    wind_mw = renewable_mw * 0.45  # 45% wind
    if wind_mw > 0.1:
        pp.create_sgen(net, bus=b[7], p_mw=wind_mw, q_mvar=0,
                       name="Wind Farm", type="WP")

    return net

# ─────────────────────────────────────────────────────────────
# 3. RUN SCENARIOS & COLLECT RESULTS
# ─────────────────────────────────────────────────────────────
scenarios = {
    "0% Renewable\n(Baseline)":   0.0,
    "30% Renewable\n(Near-term)": 0.3,
    "60% Renewable\n(Mid-term)":  0.6,
    "100% Renewable\n(VerSEAS)":  1.0,
}

net_base, b = build_base_network()

results = []
for label, share in scenarios.items():
    net = build_scenario(net_base, b, share)
    try:
        pp.runpp(net, algorithm='nr', numba=False)
        converged = True
        total_loss  = net.res_line["pl_mw"].sum()
        min_voltage = net.res_bus["vm_pu"].min()
        max_voltage = net.res_bus["vm_pu"].max()
        voltage_violations = ((net.res_bus["vm_pu"] < 0.95) |
                              (net.res_bus["vm_pu"] > 1.05)).sum()
        loading_max = net.res_line["loading_percent"].max()
        total_load  = net.load["p_mw"].sum()
        ext_grid_mw = net.res_ext_grid["p_mw"].sum()
        # Security of supply: fraction of load served locally (not from ext grid)
        local_gen   = max(0, total_load - abs(ext_grid_mw))
        sos_index   = min(1.0, local_gen / total_load)
    except:
        converged = False
        total_loss = voltage_violations = loading_max = sos_index = None
        min_voltage = max_voltage = None

    results.append({
        "Scenario":           label,
        "RE Share (%)":       int(share * 100),
        "Converged":          converged,
        "Grid Loss (MW)":     round(total_loss, 2) if converged else None,
        "Min Voltage (p.u.)": round(min_voltage, 4) if converged else None,
        "Max Voltage (p.u.)": round(max_voltage, 4) if converged else None,
        "Voltage Violations": int(voltage_violations) if converged else None,
        "Max Line Load (%)":  round(loading_max, 1) if converged else None,
        "SoS Index":          round(sos_index, 3) if converged else None,
    })

df = pd.DataFrame(results)
print("\n=== RESULTS TABLE ===")
print(df.to_string(index=False))

# ─────────────────────────────────────────────────────────────
# 4. VISUALISATIONS
# ─────────────────────────────────────────────────────────────
BLUE   = "#1F5C99"
ORANGE = "#E87722"
GREEN  = "#2E8B57"
RED    = "#CC3333"
LBLUE  = "#AED6F1"
colors = [BLUE, ORANGE, GREEN, RED]
labels = [s.replace("\n", " ") for s in df["Scenario"]]
x      = np.arange(len(labels))

fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.suptitle("Renewable Energy Integration — Security of Supply Analysis\n"
             "Inspired by VerSEAS Project | TU Dresden Chair of Energy Economics",
             fontsize=13, fontweight='bold', y=0.98)

# ── Plot 1: Grid Losses ──
ax = axes[0, 0]
bars = ax.bar(x, df["Grid Loss (MW)"], color=colors, width=0.5, edgecolor='white', linewidth=1.2)
ax.set_title("Transmission Losses vs. Renewable Share", fontweight='bold')
ax.set_ylabel("Active Power Loss (MW)")
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=9)
for bar, val in zip(bars, df["Grid Loss (MW)"]):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.05,
            f"{val:.2f} MW", ha='center', va='bottom', fontsize=9, fontweight='bold')
ax.set_ylim(0, df["Grid Loss (MW)"].max() * 1.3)
ax.grid(axis='y', alpha=0.3); ax.spines[['top','right']].set_visible(False)

# ── Plot 2: Voltage Profile ──
ax = axes[0, 1]
ax.plot(df["RE Share (%)"], df["Min Voltage (p.u.)"], 'o-', color=RED,
        linewidth=2, markersize=8, label="Min Voltage")
ax.plot(df["RE Share (%)"], df["Max Voltage (p.u.)"], 's-', color=BLUE,
        linewidth=2, markersize=8, label="Max Voltage")
ax.axhline(0.95, color='red',   linestyle='--', alpha=0.6, label="Lower limit (0.95)")
ax.axhline(1.05, color='orange',linestyle='--', alpha=0.6, label="Upper limit (1.05)")
ax.fill_between([0,100], 0.95, 1.05, alpha=0.08, color='green', label="Safe zone")
ax.set_title("Bus Voltage Profile vs. Renewable Share", fontweight='bold')
ax.set_xlabel("Renewable Penetration (%)"); ax.set_ylabel("Voltage (p.u.)")
ax.set_xlim(-5, 105); ax.legend(fontsize=8)
ax.grid(alpha=0.3); ax.spines[['top','right']].set_visible(False)

# ── Plot 3: Security of Supply Index ──
ax = axes[1, 0]
sos_vals = df["SoS Index"].values
bar_colors = [GREEN if v >= 0.7 else ORANGE if v >= 0.4 else RED for v in sos_vals]
bars = ax.bar(x, sos_vals, color=bar_colors, width=0.5, edgecolor='white', linewidth=1.2)
ax.axhline(0.7, color=GREEN,  linestyle='--', alpha=0.7, label="Good SoS (≥0.7)")
ax.axhline(0.4, color=ORANGE, linestyle='--', alpha=0.7, label="Moderate SoS (≥0.4)")
ax.set_title("Security of Supply Index\n(Local Generation / Total Load)", fontweight='bold')
ax.set_ylabel("SoS Index (0–1)")
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=9)
for bar, val in zip(bars, sos_vals):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
            f"{val:.2f}", ha='center', va='bottom', fontsize=10, fontweight='bold')
ax.set_ylim(0, 1.2); ax.legend(fontsize=8)
ax.grid(axis='y', alpha=0.3); ax.spines[['top','right']].set_visible(False)

# ── Plot 4: Generation Mix (stacked bar) ──
ax = axes[1, 1]
re_shares  = df["RE Share (%)"].values
conv_share = 100 - re_shares
solar_share = re_shares * 0.55
wind_share  = re_shares * 0.45
b1 = ax.bar(x, conv_share,  color=BLUE,   width=0.5, label="Conventional (Gas/Coal)")
b2 = ax.bar(x, solar_share, color=ORANGE, width=0.5, bottom=conv_share, label="Solar PV")
b3 = ax.bar(x, wind_share,  color=GREEN,  width=0.5,
            bottom=conv_share + solar_share, label="Wind")
ax.set_title("Generation Mix per Scenario", fontweight='bold')
ax.set_ylabel("Share of Total Generation (%)")
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=9)
ax.set_ylim(0, 115); ax.legend(fontsize=9)
ax.grid(axis='y', alpha=0.3); ax.spines[['top','right']].set_visible(False)

plt.tight_layout(rect=[0, 0, 1, 0.96])
out_path = os.path.join(OUTPUT_DIR, "renewable_grid_analysis.png")
plt.savefig(out_path, dpi=150, bbox_inches='tight')
print(f"\nVisualization saved: {out_path}")

# ─────────────────────────────────────────────────────────────
# 5. EXPORT RESULTS TABLE
# ─────────────────────────────────────────────────────────────
csv_path = os.path.join(OUTPUT_DIR, "scenario_results.csv")
df.to_csv(csv_path, index=False)
print(f"Results exported: {csv_path}")
print("\nAnalysis complete.")
