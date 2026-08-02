"""Interactive dashboard for the Renewable Energy Integration & Security of
Supply study. Reuses the same IEEE 9-bus network and scenario logic as
renewable_grid_analysis.py, exposed as a live Streamlit app.

Author: Jattin Shah — MSc Applied AI, TU Dresden
"""
import copy
import numpy as np
import pandas as pd
import pandapower as pp
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Renewable Grid — Security of Supply",
                   page_icon="⚡", layout="wide")


# ── Network + scenario logic (same as renewable_grid_analysis.py) ──
def build_base_network():
    net = pp.create_empty_network(name="VerSEAS-inspired Grid")
    b = {i: pp.create_bus(net, vn_kv=345, name=f"Bus {i}") for i in range(1, 10)}
    pp.create_ext_grid(net, bus=b[1], vm_pu=1.04, name="European Grid Connection")
    pp.create_gen(net, bus=b[2], p_mw=163, vm_pu=1.025, name="Conv_Gen_2 (Gas)")
    pp.create_gen(net, bus=b[3], p_mw=85, vm_pu=1.025, name="Conv_Gen_3 (Coal)")
    pp.create_load(net, bus=b[5], p_mw=125, q_mvar=50, name="Industrial Load")
    pp.create_load(net, bus=b[6], p_mw=90, q_mvar=30, name="Commercial Load")
    pp.create_load(net, bus=b[8], p_mw=100, q_mvar=35, name="Residential Load")
    lines = [
        (b[1], b[4], 0.0, 0.0576, 0.0), (b[4], b[5], 0.017, 0.092, 0.158),
        (b[5], b[6], 0.039, 0.17, 0.358), (b[3], b[6], 0.0, 0.0586, 0.0),
        (b[6], b[7], 0.0119, 0.1008, 0.209), (b[7], b[8], 0.0085, 0.072, 0.149),
        (b[8], b[2], 0.0, 0.0625, 0.0), (b[8], b[9], 0.032, 0.161, 0.306),
        (b[9], b[4], 0.01, 0.085, 0.176),
    ]
    for (fb, tb, r, x, c) in lines:
        pp.create_line_from_parameters(net, from_bus=fb, to_bus=tb, length_km=1,
            r_ohm_per_km=r * 100, x_ohm_per_km=x * 100, c_nf_per_km=c * 10, max_i_ka=0.9)
    return net, b


def build_scenario(net_base, b, share):
    net = copy.deepcopy(net_base)
    net.gen.loc[net.gen.name == "Conv_Gen_2 (Gas)", "p_mw"] = 163 * (1 - share)
    net.gen.loc[net.gen.name == "Conv_Gen_3 (Coal)", "p_mw"] = 85 * (1 - share)
    renewable_mw = (163 + 85) * share
    if renewable_mw * 0.55 > 0.1:
        pp.create_sgen(net, bus=b[5], p_mw=renewable_mw * 0.55, q_mvar=0,
                       name="Solar PV Farm", type="PV")
    if renewable_mw * 0.45 > 0.1:
        pp.create_sgen(net, bus=b[7], p_mw=renewable_mw * 0.45, q_mvar=0,
                       name="Wind Farm", type="WP")
    return net


def run_scenario(net_base, b, share):
    net = build_scenario(net_base, b, share)
    pp.runpp(net, algorithm="nr", numba=False)
    total_load = net.load["p_mw"].sum()
    ext = net.res_ext_grid["p_mw"].sum()
    local = max(0, total_load - abs(ext))
    return {
        "RE Share (%)": int(share * 100),
        "Grid Loss (MW)": round(net.res_line["pl_mw"].sum(), 2),
        "Min Voltage (p.u.)": round(net.res_bus["vm_pu"].min(), 4),
        "Voltage Violations": int(((net.res_bus["vm_pu"] < 0.95) |
                                   (net.res_bus["vm_pu"] > 1.05)).sum()),
        "Max Line Load (%)": round(net.res_line["loading_percent"].max(), 1),
        "SoS Index": round(min(1.0, local / total_load), 3),
    }


@st.cache_data
def run_presets():
    net_base, b = build_base_network()
    return pd.DataFrame([run_scenario(net_base, b, s) for s in (0.0, 0.3, 0.6, 1.0)])


# ── UI ──
st.title("⚡ Renewable Energy Integration — Security of Supply")
st.caption("IEEE 9-bus transmission grid · Newton-Raphson load flow (pandapower) · "
           "inspired by the VerSEAS project, TU Dresden Chair of Energy Economics")

df = run_presets()

c1, c2, c3 = st.columns(3)
c1.metric("Loss at 0% RE", f"{df.iloc[0]['Grid Loss (MW)']} MW")
c2.metric("Loss at 60% RE", f"{df.iloc[2]['Grid Loss (MW)']} MW",
          delta=f"{df.iloc[2]['Grid Loss (MW)'] - df.iloc[0]['Grid Loss (MW)']:.2f} MW")
c3.metric("Voltage violations (all scenarios)", int(df["Voltage Violations"].sum()))

st.subheader("Scenario results")
st.dataframe(df, use_container_width=True)

col1, col2 = st.columns(2)
with col1:
    fig = px.bar(df, x="RE Share (%)", y="Grid Loss (MW)",
                 title="Transmission losses vs renewable share",
                 color="Grid Loss (MW)", color_continuous_scale="Blues")
    st.plotly_chart(fig, use_container_width=True)
with col2:
    fig2 = px.line(df, x="RE Share (%)", y="SoS Index", markers=True,
                   title="Security of Supply index vs renewable share")
    fig2.update_yaxes(range=[0, 1])
    st.plotly_chart(fig2, use_container_width=True)

st.subheader("Try your own scenario")
share = st.slider("Renewable penetration (%)", 0, 100, 45, step=5) / 100
net_base, b = build_base_network()
res = run_scenario(net_base, b, share)
a, bb, cc, d = st.columns(4)
a.metric("Grid Loss", f"{res['Grid Loss (MW)']} MW")
bb.metric("Min Voltage", f"{res['Min Voltage (p.u.)']} p.u.")
cc.metric("Max Line Load", f"{res['Max Line Load (%)']}%")
d.metric("SoS Index", res["SoS Index"])

st.caption("Key finding: losses fall as local renewable generation reduces "
           "long-distance power flows, then can rise again at very high penetration "
           "as the generation topology shifts.")
