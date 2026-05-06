import csv
import os
import re
import subprocess
from pathlib import Path

import yaml


BASE_DIR = Path(__file__).resolve().parent
SALIDA_DIR = BASE_DIR / "salida"
TEMP_DIR = BASE_DIR / "temp"


def latex_escape(text: str) -> str:
    if text is None:
        return ""

    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }

    return "".join(replacements.get(char, char) for char in str(text))


def limpiar_nombre_archivo(texto: str) -> str:
    texto = texto.replace(".", "_")
    texto = re.sub(r"[^A-Za-z0-9_-]+", "_", texto)
    texto = re.sub(r"_+", "_", texto)
    return texto.strip("_")


def leer_config():
    with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def leer_vecinos(archivo_csv: Path):
    vecinos = []

    with open(archivo_csv, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        if "NOMBRE" not in reader.fieldnames:
            raise ValueError(
                f"El archivo {archivo_csv} no tiene una columna llamada NOMBRE. "
                f"Columnas encontradas: {reader.fieldnames}"
            )

        for row in reader:
            nombre = row.get("NOMBRE", "").strip()
            if nombre:
                vecinos.append(nombre)

    return vecinos


def construir_bloque_citatorio(nombre_vecino, config, manzana):
    cuerpo = config["cuerpo"].format(
        fecha_asamblea=config["fecha_asamblea"],
        hora_asamblea=config["hora_asamblea"],
        lugar_asamblea=config["lugar_asamblea"],
    )

    cuerpo_latex = latex_escape(cuerpo).replace(chr(10), r"\\[0.10cm]" + chr(10))

    bloque = rf"""
\noindent
\begin{{minipage}}[t][8.5cm][t]{{\textwidth}}
{{\small {latex_escape(config["fecha_documento"])} }}

\vspace{{0.15cm}}

\begin{{flushright}}
\small\textbf{{Asunto: {latex_escape(config["asunto"])} }}
\end{{flushright}}

\vspace{{0.15cm}}

{{\small C. {latex_escape(nombre_vecino)} }}

\vspace{{0.15cm}}

\small
\justifying
{cuerpo_latex}

\vspace{{0.10cm}}

\begin{{center}}
\includegraphics[height=1.6cm]{{{latex_escape(config["firma"])}}}
\end{{center}}

\vfill

%{{\footnotesize \textbf{{Jefe de {latex_escape(manzana["nombre"])}:}} {latex_escape(manzana["jefe"])} }}  %Comentar para no colocar Jefes de Manzana

\vspace{{0.08cm}}
\hrule
\end{{minipage}}

"""
    return bloque



def generar_tex_por_manzana(config, manzana):
    plantilla_path = BASE_DIR / "plantilla.tex"

    with open(plantilla_path, "r", encoding="utf-8") as f:
        plantilla = f.read()

    archivo_csv = BASE_DIR / manzana["archivo_csv"]
    vecinos = leer_vecinos(archivo_csv)

    bloques = [
        construir_bloque_citatorio(nombre, config, manzana)
        for nombre in vecinos
    ]

    contenido = "\n".join(bloques)
    tex_final = plantilla.replace("%CONTENIDO_CITATORIOS%", contenido)

    nombre_archivo = limpiar_nombre_archivo(manzana["nombre"])
    tex_path = TEMP_DIR / f"Citatorios_{nombre_archivo}.tex"

    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(tex_final)

    return tex_path


def compilar_pdf(tex_path: Path):
    comando = [
        "pdflatex",
        "-interaction=nonstopmode",
        "-halt-on-error",
        f"-output-directory={SALIDA_DIR}",
        str(tex_path),
    ]

    resultado = subprocess.run(
        comando,
        cwd=BASE_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    if resultado.returncode != 0:
        print("Error al compilar:", tex_path.name)
        print(resultado.stdout)
        print(resultado.stderr)
        raise RuntimeError("Falló la compilación con pdflatex")


def main():
    SALIDA_DIR.mkdir(exist_ok=True)
    TEMP_DIR.mkdir(exist_ok=True)

    config = leer_config()

    for manzana in config["manzanas"]:
        print(f"Generando citatorios para {manzana['nombre']}...")
        tex_path = generar_tex_por_manzana(config, manzana)
        compilar_pdf(tex_path)

    print("\nListo. PDFs generados en la carpeta salida/")


if __name__ == "__main__":
    main()
