
"""
Prototipo navegable de Plataforma de Consulta y Visualización de Predios.
Pantallas: 1) Consulta, 2) Resultados/mapa, 3) Detalle + diagnóstico IA.
La capa de datos y la estructura JSON se comparten conceptualmente con api.py.
"""
import json
import sqlite3
from pathlib import Path
from typing import Any

import folium
import streamlit as st
from streamlit_folium import st_folium

DB_PATH = Path(__file__).with_name("predios.db")

st.set_page_config(page_title="GISCAT | Visor Predial", page_icon="🗺️", layout="wide")

# -------------------- Datos iniciales y persistencia SQLite (DER) --------------------
DATOS_DEMO: list[dict[str, Any]] = [
    {
        "id": 1, "fmi": "50N-20451234", "cedula_catastral": "001000040128000",
        "direccion": "Calle 186 # 19-45", "municipio": "Bogotá D.C.",
        "area_m2": 245.5, "destino": "Residencial", "estado_juridico": "Formalizado",
        "lon": -74.0395, "lat": 4.76395,
    },
    {
        "id": 2, "fmi": "50N-20987654", "cedula_catastral": "001000040129000",
        "direccion": "Carrera 19 # 185-10", "municipio": "Bogotá D.C.",
        "area_m2": 510.0, "destino": "Comercial", "estado_juridico": "En trámite",
        "lon": -74.03875, "lat": 4.7639,
    },
    {
        "id": 3, "fmi": "50N-19871122", "cedula_catastral": "001000040130000",
        "direccion": "Transversal 18 # 184-80", "municipio": "Bogotá D.C.",
        "area_m2": 180.2, "destino": "Residencial", "estado_juridico": "Formalizado",
        "lon": -74.0395, "lat": 4.76335,
    },
]

def conectar() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def inicializar_db() -> None:
    with conectar() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS predios (
                id INTEGER PRIMARY KEY,
                fmi TEXT NOT NULL UNIQUE,
                cedula_catastral TEXT NOT NULL UNIQUE,
                direccion TEXT NOT NULL,
                municipio TEXT NOT NULL,
                area_m2 REAL NOT NULL,
                destino TEXT NOT NULL,
                estado_juridico TEXT NOT NULL,
                lon REAL NOT NULL,
                lat REAL NOT NULL
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM predios").fetchone()[0]
        if count == 0:
            conn.executemany("""
                INSERT INTO predios VALUES
                (:id,:fmi,:cedula_catastral,:direccion,:municipio,:area_m2,
                 :destino,:estado_juridico,:lon,:lat)
            """, DATOS_DEMO)

def obtener_predios() -> list[dict[str, Any]]:
    with conectar() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM predios ORDER BY id")]

def buscar_predios(criterio: str, termino: str, datos: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    datos = datos if datos is not None else obtener_predios()
    q = termino.strip().casefold()
    if not q:
        return datos
    campos = {
        "FMI": ["fmi"],
        "Cédula catastral": ["cedula_catastral"],
        "FMI o cédula": ["fmi", "cedula_catastral"],
        "Dirección": ["direccion"],
    }.get(criterio, ["fmi", "cedula_catastral"])
    return [p for p in datos if any(q in str(p.get(c, "")).casefold() for c in campos)]

# -------------------- Patrón Strategy: criterios de búsqueda --------------------
class EstrategiaBusqueda:
    def __init__(self, campos: list[str]):
        self.campos = campos
    def filtrar(self, predios: list[dict[str, Any]], termino: str) -> list[dict[str, Any]]:
        q = termino.strip().casefold()
        return predios if not q else [
            p for p in predios if any(q in str(p.get(c, "")).casefold() for c in self.campos)
        ]

ESTRATEGIAS = {
    "FMI": EstrategiaBusqueda(["fmi"]),
    "Cédula catastral": EstrategiaBusqueda(["cedula_catastral"]),
    "FMI o cédula": EstrategiaBusqueda(["fmi", "cedula_catastral"]),
    "Dirección": EstrategiaBusqueda(["direccion"]),
}

# -------------------- Módulo IA: diagnóstico explicable (reglas de negocio demo) --------------------
def diagnostico_ia(predio: dict[str, Any]) -> dict[str, Any]:
    hallazgos = []
    if not predio.get("fmi"):
        hallazgos.append("No se registra FMI.")
    if not predio.get("cedula_catastral"):
        hallazgos.append("No se registra cédula catastral.")
    if predio.get("estado_juridico", "").casefold() != "formalizado":
        hallazgos.append("El estado jurídico no figura como formalizado; verificar trazabilidad registral.")
    if not hallazgos:
        hallazgos.append("Identificadores completos y estado formalizado según los datos disponibles.")
    nivel = "Alto" if len(hallazgos) == 1 and "completos" in hallazgos[0] else "Revisar"
    return {
        "tipo": "diagnostico_predial",
        "version": "demo-reglas-1.0",
        "nivel": nivel,
        "hallazgos": hallazgos,
        "recomendacion": "Validar contra fuentes registrales y catastrales oficiales. Este resultado es orientativo, no una decisión jurídica.",
    }

def a_geojson(predios: list[dict[str, Any]]) -> dict[str, Any]:
    features = []
    for p in predios:
        x, y = float(p["lon"]), float(p["lat"])
        # Polígono rectangular ilustrativo; sustituir por geometría oficial en producción.
        ring = [[x-0.0003,y-0.00025],[x+0.0003,y-0.00025],
                [x+0.0003,y+0.00025],[x-0.0003,y+0.00025],[x-0.0003,y-0.00025]]
        props = {k: v for k, v in p.items() if k not in ("lon", "lat")}
        props["ia_diagnostico"] = diagnostico_ia(p)
        features.append({"type":"Feature","id":p["id"],"properties":props,
                         "geometry":{"type":"Polygon","coordinates":[ring]}})
    return {"type":"FeatureCollection","features":features}

def mapa_predios(predios: list[dict[str, Any]]) -> folium.Map:
    if predios:
        centro = [sum(p["lat"] for p in predios)/len(predios), sum(p["lon"] for p in predios)/len(predios)]
    else:
        centro = [4.7638, -74.0392]
    mapa = folium.Map(location=centro, zoom_start=16, tiles="OpenStreetMap")
    for p in predios:
        x, y = p["lon"], p["lat"]
        coords = [[y-0.00025,x-0.0003],[y-0.00025,x+0.0003],[y+0.00025,x+0.0003],
                  [y+0.00025,x-0.0003],[y-0.00025,x-0.0003]]
        color = "#238636" if p["estado_juridico"] == "Formalizado" else "#d97706"
        folium.Polygon(coords, color=color, fill=True, fill_color=color, fill_opacity=0.35,
                       tooltip=f'{p["fmi"]} | {p["cedula_catastral"]}',
                       popup=f'<b>{p["direccion"]}</b><br>Área: {p["area_m2"]} m²<br>Estado: {p["estado_juridico"]}').add_to(mapa)
    return mapa

# -------------------- Navegación: 3 pantallas --------------------
inicializar_db()
st.sidebar.title("GISCAT | Visor Predial")
pantalla = st.sidebar.radio("Navegación", ["1. Consulta", "2. Resultados y mapa", "3. Detalle + IA"])
st.sidebar.caption("Prototipo académico • Datos de ejemplo")

if "criterio" not in st.session_state:
    st.session_state.criterio = "FMI o cédula"
if "termino" not in st.session_state:
    st.session_state.termino = ""
if "predio_seleccionado" not in st.session_state:
    st.session_state.predio_seleccionado = 1

todos = obtener_predios()
encontrados = buscar_predios(st.session_state.criterio, st.session_state.termino, todos)

st.title("Plataforma de Consulta y Visualización de Predios")
st.caption("Consulta predial geográfica con respuesta estructurada y diagnóstico orientativo.")

if pantalla == "1. Consulta":
    st.header("Pantalla 1 · Consulta predial")
    st.write("Busca por FMI, cédula catastral o dirección. Los datos son demostrativos.")
    with st.form("form_consulta"):
        criterio = st.selectbox("Criterio de búsqueda", list(ESTRATEGIAS), index=list(ESTRATEGIAS).index(st.session_state.criterio))
        termino = st.text_input("Valor de búsqueda", value=st.session_state.termino,
                                placeholder="Ej. 50N-20451234")
        submitted = st.form_submit_button("Consultar predios", type="primary")
    if submitted:
        st.session_state.criterio = criterio
        st.session_state.termino = termino
        st.session_state.predio_seleccionado = 1
        st.success("Consulta actualizada. Ve a Resultados y mapa.")
    st.info("Contrato de consulta de ejemplo: GET /api/predios?criterio=FMI&termino=50N-20451234")
    with st.expander("Ver contrato JSON de respuesta"):
        st.json({"query":{"criterio":st.session_state.criterio,"termino":st.session_state.termino,
                          "total_encontrados":len(encontrados)},
                 "data":a_geojson(encontrados)})

elif pantalla == "2. Resultados y mapa":
    st.header("Pantalla 2 · Resultados y mapa")
    c1,c2,c3 = st.columns(3)
    c1.metric("Predios encontrados", len(encontrados))
    c2.metric("Formalizados", sum(p["estado_juridico"]=="Formalizado" for p in encontrados))
    c3.metric("En trámite / revisar", sum(p["estado_juridico"]!="Formalizado" for p in encontrados))
    if not encontrados:
        st.warning("No se encontraron predios con el criterio ingresado.")
    else:
        st_folium(mapa_predios(encontrados), width=None, height=500, key="mapa_resultados")
        st.dataframe([{k:p[k] for k in ["id","fmi","cedula_catastral","direccion","area_m2","estado_juridico"]} for p in encontrados],
                     use_container_width=True, hide_index=True)
        opciones = {f'{p["id"]} | {p["fmi"]} | {p["direccion"]}':p["id"] for p in encontrados}
        elegido = st.selectbox("Seleccionar predio para detalle", list(opciones))
        st.session_state.predio_seleccionado = opciones[elegido]
        st.info("Selecciona un predio y navega a la pantalla Detalle + IA.")

elif pantalla == "3. Detalle + IA":
    st.header("Pantalla 3 · Ficha predial y diagnóstico IA")
    ids = {p["id"]:p for p in todos}
    elegido = st.selectbox("Predio", list(ids), format_func=lambda i:f'{ids[i]["fmi"]} — {ids[i]["direccion"]}',
                           index=list(ids).index(st.session_state.predio_seleccionado) if st.session_state.predio_seleccionado in ids else 0)
    p = ids[elegido]
    st.session_state.predio_seleccionado = elegido
    left,right = st.columns([1.2,1])
    with left:
        st.subheader("Ficha del predio")
        st.write(f'**FMI:** {p["fmi"]}')
        st.write(f'**Cédula catastral:** {p["cedula_catastral"]}')
        st.write(f'**Dirección:** {p["direccion"]}')
        st.write(f'**Municipio:** {p["municipio"]}')
        st.write(f'**Área:** {p["area_m2"]} m²')
        st.write(f'**Destino:** {p["destino"]}')
        st.write(f'**Estado jurídico:** {p["estado_juridico"]}')
    with right:
        st.subheader("Diagnóstico IA (reglas explicables)")
        st.json(diagnostico_ia(p))
    st.subheader("JSON alineado con la respuesta de consulta")
    st.json({"data":{"predio":p,"ia_diagnostico":diagnostico_ia(p)}})
    st.warning("El diagnóstico es demostrativo y no reemplaza la validación profesional ni fuentes oficiales.")

st.divider()
st.caption("Arquitectura de prototipo: interfaz Streamlit → lógica de negocio → SQLite. API REST demostrativa disponible en api.py.")
