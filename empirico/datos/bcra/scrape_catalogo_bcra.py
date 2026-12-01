"""
Scraper del Catálogo de datos del BCRA.

La página https://www.bcra.gob.ar/catalogo_de_datos/ renderiza las tarjetas
(data-card) con un componente Vue que consume una API propia en tiempo real:

    GET https://svc-index.bcra.gob.ar/catalog-search?page=1&size=100

Esa API devuelve, para cada fuente de datos, el título, la descripción, la
metadata (tema, frecuencia, cobertura temporal, palabras clave, formatos
disponibles, notas adicionales) y los enlaces de acción (card-actions) que
en la página aparecen como botones "Acceder a la página de datos",
"Acceder a la metodología", etc.

Este script consulta la API, arma una tabla con una fila por fuente de datos
y la guarda en catalogo_bcra.csv (y opcionalmente .xlsx) dentro de esta
misma carpeta.
"""

import requests
import pandas as pd

API_URL = "https://svc-index.bcra.gob.ar/catalog-search"
PAGE_SIZE = 100  # el catálogo tiene ~46 fuentes; con 100 entra todo en una sola página

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json",
}


def fetch_all_hits() -> list[dict]:
    """Trae todos los hits del catálogo, paginando por si el total superara PAGE_SIZE."""
    hits = []
    page = 1
    total = None

    while total is None or len(hits) < total:
        resp = requests.get(
            API_URL,
            headers=HEADERS,
            params={"page": page, "size": PAGE_SIZE},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()

        total = data["hits"]["total"]["value"]
        page_hits = data["hits"]["hits"]
        if not page_hits:
            break

        hits.extend(page_hits)
        page += 1

    return hits


def hit_to_row(hit: dict) -> dict:
    """Convierte un hit de la API en una fila plana para la tabla final."""
    source = hit.get("_source", {})
    meta = source.get("processed_meta", {}) or {}

    titulo = (
        source.get("post_title")
        or source.get("title")
        or meta.get("titulo")
        or ""
    )

    enlaces = meta.get("enlaces") or []
    enlaces_texto = " | ".join(
        f"{e.get('texto_boton', '').strip()}: {e.get('url', '').strip()}"
        for e in enlaces
    )
    enlace_principal = enlaces[0]["url"] if enlaces else source.get("url", "")

    return {
        "id": hit.get("_id"),
        "titulo": titulo,
        "tema": meta.get("tema", ""),
        "descripcion": meta.get("descripcion", "") or source.get("post_excerpt", ""),
        "frecuencia": ", ".join(meta.get("frecuencia") or []),
        "cobertura_temporal_desde": meta.get("cobertura_temporal_desde", ""),
        "cobertura_temporal_hasta": meta.get("cobertura_temporal_hasta", ""),
        "fecha_ultima_actualizacion": meta.get("fecha_ultima_actualizacion", ""),
        "palabras_claves": meta.get("palabras_claves", ""),
        "formatos_disponibles": ", ".join(meta.get("formatos_disponibles") or []),
        "notas_adicionales": meta.get("notas_adicionales", ""),
        "enlace_principal": enlace_principal,
        "enlaces": enlaces_texto,
        "url_pagina_catalogo": source.get("url", ""),
    }


def main():
    hits = fetch_all_hits()
    print(f"Fuentes de datos obtenidas: {len(hits)}")

    df = pd.DataFrame(hit_to_row(h) for h in hits)
    df = df.sort_values(["tema", "titulo"]).reset_index(drop=True)

    out_csv = "catalogo_bcra.csv"
    out_xlsx = "catalogo_bcra.xlsx"
    df.to_csv(out_csv, index=False, encoding="utf-8-sig")
    df.to_excel(out_xlsx, index=False)

    print(f"Guardado: {out_csv}")
    print(f"Guardado: {out_xlsx}")
    print(df[["titulo", "tema", "formatos_disponibles"]].head(10))


if __name__ == "__main__":
    main()
