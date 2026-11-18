from pathlib import Path
import pandas as pd

CARPETA = Path(__file__).parent
SALIDA = CARPETA / "Salida"
ENTRADA = SALIDA / "lexicon.csv"
COLUMNAS = ["lemma", "articulo", "ambiguo", "es_a1_goethe"]


def verdadero(serie):
    return serie.str.strip().str.lower().eq("true")


def sustantivo_simple(lema):
    # Una palabra, solo letras, inicial mayúscula, resto minúsculas.
    # Descarta números, guiones, espacios, puntos y acrónimos.
    return (
        len(lema) >= 2
        and lema.isalpha()
        and lema[0].isupper()
        and lema[1:].islower()
    )


def main():
    df = pd.read_csv(ENTRADA, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df["lemma"] = df["lemma"].str.strip()
    print(f"Lexicon de entrada: {len(df)}")

    df = df[df["lemma"].map(sustantivo_simple) & ~verdadero(df["adj_decl"])].copy()

    # En las palabras A1, la respuesta correcta es el artículo de la lista Goethe
    usar_goethe = verdadero(df["es_a1_goethe"]) & df["articulo_goethe"].ne("")
    df.loc[usar_goethe, "articulo"] = df.loc[usar_goethe, "articulo_goethe"]
    df["ambiguo"] = df["articulo"].str.contains("/")

    df[COLUMNAS].to_csv(SALIDA / "lexicon_limpio.csv", index=False, encoding="utf-8-sig")
    print(f"lexicon_limpio.csv: {len(df)} filas, columnas {COLUMNAS}")


if __name__ == "__main__":
    main()