"""API RESTful FastAPI para la plataforma predial. Ejecutar: uvicorn api:app --reload"""
import sqlite3
from pathlib import Path
from typing import Any
from fastapi import FastAPI, HTTPException, Query

DB_PATH = Path(__file__).with_name("predios.db")
app = FastAPI(title="API Plataforma Predial", version="1.0.0",
              description="API académica de consulta predial. Datos demostrativos.")

def rows() -> list[dict[str, Any]]:
    if not DB_PATH.exists():
        raise HTTPException(503, "Base de datos no inicializada. Ejecuta primero streamlit run main.py.")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM predios ORDER BY id")]
    finally:
        conn.close()

def ia(p: dict[str, Any]) -> dict[str, Any]:
    hallazgos = []
    if not p.get("fmi"): hallazgos.append("No se registra FMI.")
    if not p.get("cedula_catastral"): hallazgos.append("No se registra cédula catastral.")
    if p.get("estado_juridico", "").casefold() != "formalizado":
        hallazgos.append("Estado distinto de formalizado; verificar trazabilidad.")
    if not hallazgos: hallazgos.append("Identificadores completos y estado formalizado según datos disponibles.")
    return {"tipo":"diagnostico_predial","version":"demo-reglas-1.0",
            "nivel":"Alto" if len(hallazgos)==1 and "completos" in hallazgos[0] else "Revisar",
            "hallazgos":hallazgos,
            "recomendacion":"Validar con fuentes oficiales. Resultado orientativo, no decisión jurídica."}

def feature(p: dict[str, Any]) -> dict[str, Any]:
    x,y=p["lon"],p["lat"]
    ring=[[x-.0003,y-.00025],[x+.0003,y-.00025],[x+.0003,y+.00025],
          [x-.0003,y+.00025],[x-.0003,y-.00025]]
    props={k:v for k,v in p.items() if k not in ("lon","lat")}
    props["ia_diagnostico"]=ia(p)
    return {"type":"Feature","id":p["id"],"properties":props,
            "geometry":{"type":"Polygon","coordinates":[ring]}}

@app.get("/api/health")
def health():
    return {"status":"ok","service":"plataforma-predial","version":"1.0.0"}

@app.get("/api/predios")
def consultar_predios(criterio: str = Query("ambos", description="fmi, cedula, ambos o direccion"),
                      termino: str = Query("", description="Texto parcial de búsqueda")):
    campos={"fmi":["fmi"],"cedula":["cedula_catastral"],"ambos":["fmi","cedula_catastral"],
            "direccion":["direccion"]}
    if criterio not in campos:
        raise HTTPException(400, "Criterio inválido. Use fmi, cedula, ambos o direccion.")
    q=termino.strip().casefold()
    found=[p for p in rows() if not q or any(q in str(p[c]).casefold() for c in campos[criterio])]
    return {"query":{"criterio":criterio,"termino":termino,"total_encontrados":len(found)},
            "data":{"type":"FeatureCollection","features":[feature(p) for p in found]}}

@app.get("/api/predios/{predio_id}")
def detalle_predio(predio_id: int):
    p=next((p for p in rows() if p["id"]==predio_id),None)
    if p is None: raise HTTPException(404,"Predio no encontrado")
    return {"data":{"predio":p,"ia_diagnostico":ia(p)}}

@app.get("/api/predios/{predio_id}/diagnostico")
def diagnostico_predio(predio_id: int):
    p=next((p for p in rows() if p["id"]==predio_id),None)
    if p is None: raise HTTPException(404,"Predio no encontrado")
    return {"data":{"predio_id":predio_id,"ia_diagnostico":ia(p)}}
