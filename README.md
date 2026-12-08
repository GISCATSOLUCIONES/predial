# Plataforma de Consulta y Visualización de Predios — Proyecto Final

## Incluye
- `main.py`: prototipo Streamlit con 3 pantallas navegables (Consulta, Resultados/mapa, Detalle + IA).
- `api.py`: API RESTful FastAPI con endpoints y respuestas JSON.
- `predios.db`: se crea automáticamente al iniciar Streamlit; SQLite representa el DER implementado.
- `requirements.txt`: dependencias.

## Instalación
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecutar la interfaz
```bash
streamlit run main.py
```
La primera ejecución crea la base SQLite con datos de ejemplo.

## Ejecutar API
Con la base creada:
```bash
uvicorn api:app --reload
```
- GET `/api/health`
- GET `/api/predios?criterio=ambos&termino=50N`
- GET `/api/predios/1`
- GET `/api/predios/1/diagnostico`
- Documentación interactiva: `/docs`

Criterios API: `fmi`, `cedula`, `ambos`, `direccion`.

## Contrato JSON ilustrativo
Consulta devuelve:
```json
{
  "query": {
    "criterio": "ambos",
    "termino": "50N",
    "total_encontrados": 1
  },
  "data": {
    "type": "FeatureCollection",
    "features": [
      {
        "type": "Feature",
        "id": 1,
        "properties": {
          "fmi": "50N-20451234",
          "cedula_catastral": "001000040128000",
          "ia_diagnostico": {
            "tipo": "diagnostico_predial",
            "version": "demo-reglas-1.0",
            "nivel": "Alto",
            "hallazgos": [],
            "recomendacion": "Validar con fuentes oficiales."
          }
        },
        "geometry": {
          "type": "Polygon",
          "coordinates": []
        }
      }
    ]
  }
}
```

## Trazabilidad técnica
- Requisitos funcionales sugeridos: búsqueda por FMI/cédula/dirección, carga/consulta de predios, mapa, ficha y diagnóstico.
- Strategy: selección del criterio de búsqueda.
- Persistencia: SQLite tabla `predios` (id, FMI, cédula, dirección, municipio, área, destino, estado, lon, lat).
- Módulo IA: diagnóstico explicable basado en reglas, no un modelo ML entrenado.
- Arquitectura de alto nivel: UI Streamlit → lógica de aplicación → persistencia SQLite; API FastAPI expone contratos REST.

## Importante para la entrega académica
El código por sí solo NO sustituye los artefactos documentales exigidos. Debes integrar en el PDF los diagramas UML, C4 (contexto/contenedores/componentes), ADR formales, DER gráfico, matriz de trazabilidad requisito–API–pantalla–prueba y explicar el módulo IA. También debes grabar la sustentación de 7 minutos y publicar el enlace del prototipo. Los datos y polígonos incluidos son ficticios/demostrativos; sustituir por datos autorizados y geometrías reales antes de uso profesional.
<img width="1886" height="977" alt="image" src="https://github.com/user-attachments/assets/056f31a7-ad41-4462-9999-0eae1ba482f0" />
<img width="1872" height="982" alt="image" src="https://github.com/user-attachments/assets/1b6f5843-1c8e-4e40-a52d-381006751f68" />
<img width="1897" height="955" alt="image" src="https://github.com/user-attachments/assets/661955af-7100-405d-b90c-4f1e3b76f964" />



