import streamlit as st
import folium
from streamlit_folium import st_folium
import osmnx as ox
import networkx as nx
from datetime import datetime
import time

st.set_page_config(page_title="Kigali Traffic Live", layout="wide")
st.title("🏙️ Kigali Real-Time Traffic Management")

@st.cache_resource
def get_graph():
    # Gukuramo imihanda yose
    G = ox.graph_from_place("Kigali, Rwanda", network_type='drive')
    G = ox.add_edge_speeds(G)
    G = ox.add_edge_travel_times(G)
    return G

G = get_graph()

# 1. LIVE CLOCK & TRAFFIC STATUS
now = datetime.now()
current_time = now.strftime("%H:%M:%S")
hour = now.hour

# Amasaha ya Ambutiyaje nyayo muri Kigali (Morning & Evening Rush)
is_rush_hour = (7 <= hour <= 9) or (16 <= hour <= 20)

st.sidebar.subheader("🕒 Real-Time Info")
st.sidebar.markdown(f"**Isaha y'ubu:** `{current_time}`")

if is_rush_hour:
    speed, status, color = "7 - 15 km/h", "HEAVY AMBUTIYAJE", "red"
    st.sidebar.error(f"⚠️ {status}")
else:
    speed, status, color = "40 - 55 km/h", "CLEAR ROAD", "green"
    st.sidebar.success(f"✅ {status}")

st.sidebar.metric("Umuvuduko rwagati", speed)

# 2. INPUTS
st.sidebar.header("📍 Navigation")
u_orig = st.sidebar.text_input("Hava (Origin):", "Remera")
u_dest = st.sidebar.text_input("Hajya (Destination):", "Nyarugenge")

if 'nav' not in st.session_state:
    st.session_state.nav = None

# 3. LOGIC YO GUTANDUKANYA IMIHANDA (MAIN vs ALTERNATIVE)
if st.sidebar.button("SHAKA INZIRA ZOMBI"):
    try:
        o_ll = ox.geocoder.geocode(f"{u_orig}, Kigali, Rwanda")
        d_ll = ox.geocoder.geocode(f"{u_dest}, Kigali, Rwanda")
        o_node = ox.distance.nearest_nodes(G, X=o_ll[1], Y=o_ll[0])
        d_node = ox.distance.nearest_nodes(G, X=d_ll[1], Y=d_ll[0])

        # --- INZIRA 1: MAIN (Red/Green based on time) ---
        route_main = nx.shortest_path(G, o_node, d_node, weight='length')
        
        # --- INZIRA 2: ALTERNATIVE (Green Line - Forced Bypass) ---
        # Dukoresha 'travel_time' ikaba izwiho kunyura mu tuyira twa shortcuts
        route_alt = nx.shortest_path(G, o_node, d_node, weight='travel_time')

        def get_coords(route):
            nodes_gdf = ox.graph_to_gdfs(G, edges=False)
            return list(zip(nodes_gdf.loc[route].geometry.y, nodes_gdf.loc[route].geometry.x))

        st.session_state.nav = {
            "main": get_coords(route_main),
            "alt": get_coords(route_alt),
            "orig": o_ll, "dest": d_ll,
            "xy_orig": f"X:{round(o_ll[1],4)}, Y:{round(o_ll[0],4)}",
            "xy_dest": f"X:{round(d_ll[1],4)}, Y:{round(d_ll[0],4)}"
        }
    except Exception as e:
        st.error(f"Izina ry'agace ryanze: {e}")

# 4. DISPLAY COORDINATES
if st.session_state.nav:
    nav = st.session_state.nav
    c1, c2 = st.columns(2)
    c1.info(f"📍 Start Point: {nav['xy_orig']}")
    c2.warning(f"🏁 End Point: {nav['xy_dest']}")

# 5. IKARITA
m = folium.Map(location=[-1.9441, 30.0619], zoom_start=13)

if st.session_state.nav:
    n = st.session_state.nav
    # Shushanya MAIN (Umutuku niba hari jam)
    folium.PolyLine(n["main"], color=color, weight=9, opacity=0.7, tooltip="Main Road").add_to(m)
    
    # Shushanya ALTERNATIVE (Icyatsi kibengerana - Dash line)
    # Iyi nyura ukwayo mu duhanda mwayira
    folium.PolyLine(n["alt"], color="blue", weight=5, opacity=0.9, dash_array='10', tooltip="Alternative (Bypass)").add_to(m)
    
    folium.Marker(n["orig"], icon=folium.Icon(color='green')).add_to(m)
    folium.Marker(n["dest"], icon=folium.Icon(color='red')).add_to(m)

st_folium(m, width=1100, height=500, key="kigali_pro_map")
