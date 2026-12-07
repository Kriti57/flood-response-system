import json
from pathlib import Path

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium


# --------------------------------------------------
# Configuration
# --------------------------------------------------

HERE = Path(__file__).parent
ROOT = HERE.parent
RESULTS_DIR = HERE / "results"
MAP_CENTER = [27.9226, 85.1490]

# Phase 1 files, used when a scenario file has not arrived yet
FALLBACKS = {
    "flood": ROOT / "module_a_flood_detection" / "outputs" / "sample_output_DEMO_sen1floods11_chip.json.json",
    "risk": ROOT / "module_b_risk_scoring" / "sample_output" / "risk_output.json",
    "allocation": ROOT / "module_c_allocation" / "allocation_output.json",
    "routes": ROOT / "module_d_routing" / "route_output.json",
}

STAGE_NAMES = {
    "flood": "Flood detection",
    "risk": "Risk scoring",
    "allocation": "Allocation",
    "routes": "Routing",
}


# --------------------------------------------------
# Helper functions
# --------------------------------------------------

def candidate_paths(kind, sid):
    """Where to look for a scenario file. Scenario 3 reuses scenario 2 risk."""
    risk_id = 2 if sid == 3 else sid
    if kind == "flood":
        return [RESULTS_DIR / f"flood_s{sid}.json"]
    if kind == "risk":
        return [ROOT / "module_b_risk_scoring" / "scenario_outputs" / f"risk_s{risk_id}.json",
                RESULTS_DIR / f"risk_s{risk_id}.json"]
    if kind == "allocation":
        return [ROOT / "module_c_allocation" / "scenario_outputs" / f"allocation_s{sid}.json",
                RESULTS_DIR / f"allocation_s{sid}.json"]
    if kind == "routes":
        return [ROOT / "module_d_routing" / "scenario_outputs" / f"routes_s{sid}.json",
                RESULTS_DIR / f"routes_s{sid}.json"]
    return []


def load_scenario_data(kind, sid):
    """Returns (data, used_fallback)."""
    for path in candidate_paths(kind, sid):
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8")), False
    return json.loads(FALLBACKS[kind].read_text(encoding="utf-8")), True


def show_markdown_file(path, missing_message):
    if path.exists():
        st.markdown(path.read_text(encoding="utf-8"))
    else:
        st.info(missing_message)


def risk_color(score):
    if score >= 0.7:
        return "🔴"
    elif score >= 0.4:
        return "🟠"
    else:
        return "🟢"


def marker_style(resource_id):
    if resource_id.startswith("RescueTeam"):
        return {"color": "red", "icon": "user-shield"}
    elif resource_id.startswith("Ambulance"):
        return {"color": "blue", "icon": "plus"}
    elif resource_id.startswith("Boat"):
        return {"color": "darkgreen", "icon": "ship"}
    else:
        return {"color": "gray", "icon": "question"}


# --------------------------------------------------
# Page configuration + custom styling
# --------------------------------------------------

st.set_page_config(
    page_title="Disaster Response Optimization",
    page_icon="🌊",
    layout="wide"
)

st.markdown("""
<style>
    .main-header { font-size: 2.2rem; font-weight: 700; margin-bottom: 0; }
    .sub-header { font-size: 1.1rem; color: #9ca3af; margin-top: 0; }
    div[data-testid="stMetric"] {
        background-color: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 14px 18px;
    }
    div[data-testid="stDataFrame"] { border-radius: 8px; overflow: hidden; }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# Scenario selection
# --------------------------------------------------

scenarios = json.loads((ROOT / "shared" / "scenarios.json").read_text(encoding="utf-8"))["scenarios"]
scenario_by_name = {s["name"]: s for s in scenarios}

st.sidebar.header("Scenario")
scenario_name = st.sidebar.selectbox("Choose a flood scenario", list(scenario_by_name.keys()), index=1)
scenario = scenario_by_name[scenario_name]
sid = scenario["id"]
st.sidebar.caption(
    f"Flood x {scenario['flood_multiplier']} | Resources x {scenario['resource_multiplier']}"
)

flood_data, flood_fb = load_scenario_data("flood", sid)
risk_data, risk_fb = load_scenario_data("risk", sid)
allocation_data, alloc_fb = load_scenario_data("allocation", sid)
route_data, route_fb = load_scenario_data("routes", sid)

fallback_stages = [STAGE_NAMES[k] for k, used in
                   {"flood": flood_fb, "risk": risk_fb, "allocation": alloc_fb, "routes": route_fb}.items() if used]


# --------------------------------------------------
# Header
# --------------------------------------------------

st.markdown('<p class="main-header">🌊 Multimodal Geospatial AI for Disaster Response Optimization</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Trishuli / Nuwakot, Nepal — Emergency Response Dashboard</p>', unsafe_allow_html=True)

st.info(
    "📍 Simulated flood-response scenario inspired by the August 2026 Bhote Koshi-Trishuli flood event. "
    f"Showing: **{scenario_name}**.",
    icon="ℹ️"
)

if fallback_stages:
    st.warning(
        "Scenario files not found yet for: " + ", ".join(fallback_stages) +
        ". Showing Phase 1 data for those stages."
    )


# --------------------------------------------------
# Convert data to DataFrames
# --------------------------------------------------

flood_df = pd.DataFrame(flood_data)
risk_df = pd.DataFrame(risk_data)
allocation_df = pd.DataFrame(allocation_data)


# --------------------------------------------------
# Key metrics
# --------------------------------------------------

total_population = risk_df["population_affected"].sum()
highest_risk = risk_df["risk_score"].max()
highest_risk_zone = risk_df.loc[risk_df["risk_score"].idxmax(), "zone_id"]
resources = len(allocation_df)

col1, col2, col3, col4 = st.columns(4)
col1.metric("🗺️ Zones Monitored", len(flood_df))
col2.metric("👥 Population Affected", f"{total_population:,}")
col3.metric("⚠️ Highest Risk Zone", f"{highest_risk_zone} ({highest_risk:.2f})")
col4.metric("🚨 Resources Deployed", resources)


# --------------------------------------------------
# Flood + Risk tables
# --------------------------------------------------

st.divider()

left, right = st.columns(2)

with left:
    st.subheader("🌊 Flood Detection")
    st.caption("Source: U-Net (ResNet34), Sentinel-1 SAR — IoU 0.59, F1 0.742")

    flood_display = flood_df.copy()
    flood_display["flood_pct"] = (flood_display["flood_pct"] * 100).round(1)
    flood_display["mask_confidence"] = (flood_display["mask_confidence"] * 100).round(1)
    flood_display.columns = ["Zone", "Flood %", "Confidence %"]
    st.dataframe(flood_display, width="stretch", hide_index=True)

with right:
    st.subheader("⚠️ Risk Assessment")
    st.caption("Risk = weighted(flood %, population, road access, rainfall)")

    risk_display = risk_df[
        ["zone_id", "risk_score", "population_affected", "road_accessibility", "priority_rank"]
    ].copy()
    risk_display["risk_level"] = risk_display["risk_score"].apply(risk_color)
    risk_display = risk_display[["risk_level", "zone_id", "risk_score", "population_affected", "road_accessibility", "priority_rank"]]
    risk_display.columns = ["", "Zone", "Risk Score", "Population", "Road Access", "Priority"]
    st.dataframe(risk_display, width="stretch", hide_index=True)


# --------------------------------------------------
# Allocation comparison
# --------------------------------------------------

st.divider()
st.subheader("📊 Optimized vs Baseline Allocation")

zones_covered = allocation_df["assigned_zone"].dropna().nunique()

if sid == 2:
    col_a, col_b, col_c = st.columns(3)
    col_a.metric("Baseline (Greedy)", "85.26")
    col_b.metric("Optimized (ILP)", "88.10", delta="+3.3%")
    col_c.metric("Zones Covered", f"{zones_covered} of {len(risk_df)}")
    st.caption(
        "Phase 1 run on the severe flood scenario. Score = sum of (risk_score x people_covered). "
        "The fleet (5 rescue teams, 8 ambulances, 3 boats) is an assumed scenario, not official data. "
        "See the Results panel below for the numbers on all three scenarios."
    )
else:
    st.metric("Zones Covered", f"{zones_covered} of {len(risk_df)}")
    st.info("Optimized vs baseline numbers for this scenario are in the Results panel below.")


# --------------------------------------------------
# Resource allocation
# --------------------------------------------------

st.divider()
st.subheader("🚑 Resource Allocation")

alloc_tab1, alloc_tab2 = st.tabs(["Table", "By Type"])

with alloc_tab1:
    allocation_display = allocation_df[["resource_id", "assigned_zone"]].copy()
    allocation_display["assigned_zone"] = allocation_display["assigned_zone"].fillna("Unassigned")
    allocation_display.columns = ["Resource", "Assigned Zone"]
    st.dataframe(allocation_display, width="stretch", hide_index=True)

with alloc_tab2:
    type_counts = allocation_df["resource_id"].apply(
        lambda r: "Rescue Team" if r.startswith("RescueTeam")
        else "Ambulance" if r.startswith("Ambulance")
        else "Boat" if r.startswith("Boat") else "Other"
    ).value_counts()
    st.bar_chart(type_counts)


# --------------------------------------------------
# Map
# --------------------------------------------------

st.divider()
st.subheader("🗺️ Response Map")
st.caption("🔴 Rescue Teams &nbsp;&nbsp; 🔵 Ambulances &nbsp;&nbsp; 🟢 Boats", unsafe_allow_html=True)

m = folium.Map(location=MAP_CENTER, zoom_start=12, tiles="OpenStreetMap")

for resource in allocation_data:
    style = marker_style(resource["resource_id"])
    zone_label = resource["assigned_zone"] or "Unassigned"

    folium.Marker(
        location=[resource["base_lat"], resource["base_lng"]],
        popup=f"<b>{resource['resource_id']}</b><br>Assigned Zone: {zone_label}",
        tooltip=resource["resource_id"],
        icon=folium.Icon(icon=style["icon"], prefix="fa", color=style["color"])
    ).add_to(m)

for route_item in route_data:
    folium.PolyLine(
        locations=route_item["route"],
        popup=f"{route_item['resource_id']} - ETA: {route_item['eta_minutes']} min",
        weight=4,
        color="#4a90d9",
        opacity=0.8
    ).add_to(m)

m.fit_bounds([[27.90, 85.14], [27.95, 85.16]])

st_folium(m, width=None, height=600)


# --------------------------------------------------
# Routing information
# --------------------------------------------------

st.divider()
st.subheader("🚨 Dynamic Routing")

if route_data:
    route_display = pd.DataFrame(route_data)[["resource_id", "eta_minutes"]]
    route_display.columns = ["Resource", "ETA (minutes)"]
    st.dataframe(route_display, width="stretch", hide_index=True)
else:
    st.info("No routes for this scenario.")


# --------------------------------------------------
# Results panel (Phase 2 Review 1)
# --------------------------------------------------

st.divider()
with st.expander("📈 Results (Phase 2 Review 1)", expanded=False):
    tab_alloc, tab_route, tab_sens, tab_model = st.tabs(
        ["Allocation", "Routing", "Risk sensitivity", "Flood model"]
    )

    with tab_alloc:
        show_markdown_file(ROOT / "module_c_allocation" / "results.md",
                           "Allocation results not available yet.")

    with tab_route:
        show_markdown_file(ROOT / "module_d_routing" / "routing_results.md",
                           "Routing results not available yet.")

    with tab_sens:
        sens_path = ROOT / "module_b_risk_scoring" / "sensitivity.csv"
        if sens_path.exists():
            st.dataframe(pd.read_csv(sens_path), width="stretch", hide_index=True)
            st.caption("Zone rank under different weight sets and scenarios.")
        else:
            st.info("Sensitivity table not available yet.")

    with tab_model:
        m1, m2 = st.columns(2)
        m1.metric("Test IoU", "0.59")
        m2.metric("Test F1", "0.742")
        st.caption("U-Net (ResNet34 encoder) on Sen1Floods11 test chips.")
        table_path = ROOT / "module_a_flood_detection" / "figures" / "iou_f1_table.md"
        if table_path.exists() and table_path.read_text(encoding="utf-8").strip():
            st.markdown("\n".join(table_path.read_text(encoding="utf-8").splitlines()[1:]))
        figures = sorted((ROOT / "module_a_flood_detection" / "figures").glob("*.png"))
        if figures:
            for fig in figures:
                st.image(str(fig), caption=fig.stem)
        else:
            st.info("Prediction figures not available yet.")


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()
st.caption(
    "Flood detection uses a Sen1Floods11 benchmark chip, not Nepal imagery. "
    "Scenarios are made by scaling the flood output and the resource fleet."
)