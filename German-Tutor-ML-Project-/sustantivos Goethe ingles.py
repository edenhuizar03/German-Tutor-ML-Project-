
from pathlib import Path
import unicodedata
import pandas as pd

# Archivos de entrada
CARPETA = Path(__file__).parent
CARPETA_DATOS = CARPETA / "Srcs"

ARCHIVO_GOETHE = CARPETA_DATOS / "sustantivos_a1.csv"
ARCHIVO_DEUTSCH = CARPETA_DATOS / "german_vocab_a1_c2_deustsch-karten.csv"

# Archivos de salida
ARCHIVO_RESULTADO = CARPETA / "nouns_a1_w_english.csv"
ARCHIVO_PENDIENTES = CARPETA / "nouns_non_Goethe_coincidences.csv"


def leer_csv(ruta):
    # Lee un CSV y tolera un posible BOM de UTF-8
    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {ruta}")

    return pd.read_csv(ruta, encoding="utf-8-sig")


def normalizar(palabra):
    #usando Unicode
    if pd.isna(palabra):
        return ""

    palabra = unicodedata.normalize("NFC", str(palabra))
    return " ".join(palabra.casefold().split())


def main():
    # 1. Cargar los archivos
    goethe = leer_csv(ARCHIVO_GOETHE)
    deutsch = leer_csv(ARCHIVO_DEUTSCH)
    print("\n--- DIAGNÓSTICO ---")
    print("Columnas:", deutsch.columns.tolist())

    print("\nPrimeras filas:")
    print(deutsch.head(5).to_string(index=False))

    print("\nFilas alrededor de Haus:")
    print(deutsch.iloc[134:136].to_string(index=False))

    # 2. Comprobar que existan las columnas necesarias
    columnas_goethe = {"lema", "articulo"}
    columnas_deutsch = {
        "word", "article", "english", "pos", "level"
    }

    if not columnas_goethe.issubset(goethe.columns):
        raise ValueError(
            f"Faltan columnas en Goethe: "
            f"{columnas_goethe - set(goethe.columns)}"
        )

    if not columnas_deutsch.issubset(deutsch.columns):
        raise ValueError(
            f"Faltan columnas en deutsch-karten: "
            f"{columnas_deutsch - set(deutsch.columns)}"
        )

    # 3. Filtrar únicamente sustantivos de nivel A1
    deutsch["pos"] = deutsch["pos"].fillna("").str.strip().str.lower()
    deutsch["level"] = deutsch["level"].fillna("").str.strip().str.upper()

    sustantivos = deutsch[
        deutsch["pos"].isin(["der", "die", "das"])     
    ].copy()

    # 4. Crear una clave de comparación en ambos archivos
    goethe["clave"] = goethe["lema"].apply(normalizar)
    sustantivos["clave"] = sustantivos["word"].apply(normalizar)

    # Excluir registros sin palabra
    sustantivos = sustantivos[sustantivos["clave"] != ""].copy()

    # 5. Preparar los datos complementarios
    columnas = ["clave", "word", "article", "english"]

    # Añadir el plural si está disponible
    if "plural" in sustantivos.columns:
        columnas.append("plural")

    # Añadir la categoría temática si está disponible
    if "topic" in sustantivos.columns:
        columnas.append("topic")

    datos = sustantivos[columnas].copy()

    # Evitar duplicados idénticos sin perder traducciones distintas
    datos = datos.drop_duplicates()

    # Si una palabra tiene varias traducciones, conservarlas todas
    agregaciones = {
        col: (
            lambda serie: "; ".join(
                dict.fromkeys(
                    str(valor).strip()
                    for valor in serie
                    if pd.notna(valor) and str(valor).strip()
                )
            )
        )
        for col in columnas
        if col != "clave"
    }

    datos = datos.groupby("clave", as_index=False).agg(agregaciones)

    # 6. Cruzar Goethe con los datos complementarios
    resultado = goethe.merge(
        datos,
        on="clave",
        how="left",
        indicator=True
    )

    # 7. Separar coincidencias y palabras pendientes
    coincidencias = resultado[resultado["_merge"] == "both"].copy()
    pendientes = resultado[resultado["_merge"] == "left_only"].copy()

    # Renombrar las columnas complementarias
    renombres = {
        "word": "palabra_deutsch_karten",
        "article": "articulo_deutsch_karten",
        "english": "english",
        "plural": "plural_deutsch_karten",
        "topic": "tema_deutsch_karten",
    }

    coincidencias = coincidencias.rename(columns=renombres)
    pendientes = pendientes.rename(columns=renombres)

    # Eliminar columnas auxiliares
    for df in (coincidencias, pendientes):
        df.drop(
            columns=["clave", "_merge"],
            errors="ignore",
            inplace=True
        )

    # 8. Guardar resultados
    coincidencias.to_csv(
        ARCHIVO_RESULTADO,
        index=False,
        encoding="utf-8-sig"
    )

    pendientes.to_csv(
        ARCHIVO_PENDIENTES,
        index=False,
        encoding="utf-8-sig"
    )

    # 9. Mostrar resumen
    total = len(goethe)
    encontradas = len(coincidencias)
    sin_coincidencia = len(pendientes)

    print("\n--- RESUMEN DEL CRUCE ---")
    print(f"Sustantivos Goethe: {total}")
    print(f"Sustantivos A1 en deutsch-karten: {len(sustantivos)}")
    print(f"Coincidencias: {encontradas}")
    print(f"Sin coincidencia: {sin_coincidencia}")

    if total:
        print(f"Cobertura: {encontradas / total:.1%}")

    print(f"\nResultado: {ARCHIVO_RESULTADO.name}")
    print(f"Pendientes: {ARCHIVO_PENDIENTES.name}")


if __name__ == "__main__":
    main()
