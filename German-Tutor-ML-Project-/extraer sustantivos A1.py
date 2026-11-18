"""
Extrae los sustantivos (der/die/das + palabra) de la lista de vocabulario A1
en PDF y los guarda en una tabla para revisarla en Excel.


Salida (en la misma carpeta del script):
    sustantivos_a1.csv    (incluye umlauts y etzet β)
    sustantivos_a1.xlsx

Columnas:
    articulo      der / die / das (o "der/die" si trae dos)
    lema          la palabra en alemán
    lema_norm     la palabra normalizada (minúsculas, ä->ae, ö->oe, ü->ue, ß->ss)
    plural_raw    lo que el PDF anota como plural (por ejemplo "-en", "-e"); se deja
                  tal cual porque es una abreviatura, no la palabra completa
    solo_plural   True si la entrada está marcada (pl.)
    pagina        página del PDF
    linea         línea original
"""

import re
import sys
from pathlib import Path

import pandas as pd

ARTICULO = r"(?:der|die|das)"


PATRON = re.compile(
    rf"^\s*(?P<art>{ARTICULO}(?:/{ARTICULO})?)\s+"

    r"(?P<lema>[A-ZÄÖÜ][\wÄÖÜäöüß\-]*)"

    r"(?P<resto>.*)$"
)

# Plural anotado justo después de la palabra: ", -en" / ",-e" / ", -Ä" / ", –" ...
PLURAL = re.compile(r"^\s*,\s*(?P<plural>[-–=¨]\S*)")


def normalizar(palabra: str) -> str:
    # Minúsculas y umlauts a su forma ASCII, para cruzar fuentes.

    p = palabra.lower()
    for origen, destino in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        p = p.replace(origen, destino)
    return p


def parsear_linea(linea: str):
    #Devuelve un dict con los campos si la línea es un sustantivo, si no None.
    m = PATRON.match(linea)
    if not m:
        return None
    resto = m.group("resto")
    mp = PLURAL.match(resto)
    return {
        "articulo": m.group("art"),
        "lema": m.group("lema"),
        "lema_norm": normalizar(m.group("lema")),
        "plural_raw": mp.group("plural").rstrip(",") if mp else "",
        "solo_plural": "(pl.)" in resto,
        "linea": linea.strip(),
    }


# Lista alfabética: páginas 9 a 27 del PDF (la 28 es bibliografía)
PAGINAS_LISTA = range(9, 28)

def extraer(pdf_path: Path) -> pd.DataFrame:
    import pdfplumber

    filas = []
    with pdfplumber.open(pdf_path) as pdf:
        for num in PAGINAS_LISTA:
            texto = pdf.pages[num - 1].extract_text() or ""
            for linea in texto.splitlines():
                fila = parsear_linea(linea)
                if fila:
                    fila["pagina"] = num
                    filas.append(fila)

    df = pd.DataFrame(filas)
    if df.empty:
        return df
    df = df.drop_duplicates(subset=["articulo", "lema"]).reset_index(drop=True)
    columnas = ["articulo", "lema", "lema_norm", "plural_raw", "solo_plural", "pagina", "linea"]
    return df[columnas]


def main():
    pdf_path = Path(__file__).parent / "Srcs/A1_Wortliste_GoetheInsitut.pdf"
    df = extraer(pdf_path)


    if df.empty:
        print("No se encontraron sustantivos. Revisa que el PDF tenga texto seleccionable.")
        sys.exit(1)

    salida = Path(__file__).parent
    df.to_csv(salida / "sustantivos_a1.csv", index=False, encoding="utf-8-sig")
    try:
        df.to_excel(salida / "sustantivos_a1.xlsx", index=False)
    except ImportError:
        print("Instala openpyxl para generar el .xlsx (pip install openpyxl).")

    print(f"Sustantivos encontrados: {len(df)}")
    print(df["articulo"].value_counts().to_string())
    print("Revisa a mano las filas con articulo doble y las de solo_plural.")


if __name__ == "__main__":
    main()



