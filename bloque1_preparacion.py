
"""Práctica Bloque 1 del Mundial 2026.

Ejecución: python G23_Bloque1_funciones.py

se incluye una breve conclusión debjo de cada apartado donde se resumen las dificultades encontradas y cómo se trataron
"""

import re
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline

def preparar_datos():
    # ## 1. Importar y explorar los CSV
    # ### 1.1. Preparar las carpetas
    # vamos a crear una carpeta llamada csv_comas a la que agregaremos copias de todos los archivos .csv unificando el separados a coma para facilitar su trato posterior

    import pandas as pd
    from pathlib import Path

    carpeta = Path("datasetsWC26")
    carpeta_salida = carpeta / "csv_comas"
    print(carpeta_salida.mkdir(exist_ok=True))



    print("Estoy en:")
    print(Path.cwd())

    print("Archivos que veo:")
    for archivo in Path.cwd().iterdir():
        print(archivo.name)

    # ### 1.2. Crear copias con comas
    # Para cada archivo leemos su encabezado con open y readline. Si contiene punto y coma, usamos sep=";"; en caso contrario usamos coma. Guardamos las copias con coma dentro de csv_comas, sin sobrescribir originales.

    archivos = [
        "2001eurocopa_fem_stats.csv",
        "2026match_lineups.csv",
        "2026match_register.csv",
        "2026nationalteams.csv",
        "2026player_stats.csv",
        "2026squads_and_players.csv",
        "matches_mundial202.csv",
        "matches_mundial2026.csv",
        "index_referees.csv",
        "tournament_stages.csv",
        "worldcup_venues.csv"
    ]

    # Elegimos el separador a partir del encabezado de cada original.
    # Válido para estos archivos: encabezados simples separados por , o ;.
    for nombre in archivos:
        with open(carpeta / nombre, encoding="utf-8-sig") as archivo:
            encabezado = archivo.readline()

        if ";" in encabezado:
            separador = ";"
        else:
            separador = ","

        print("Leyendo:", nombre, "Separador:", separador)
        df = pd.read_csv(
            carpeta / nombre, sep=separador,
            encoding="utf-8-sig", dtype=str, keep_default_na=False
        )
        df.to_csv(
            carpeta_salida / nombre, sep=",", index=False,
            encoding="utf-8-sig"
        )

    # ### 1.3. Importar las copias
    # Se usa un único bucle de lectura. El diccionario originales conserva los DataFrames cargados desde csv_comas, identificados por el nombre completo del archivo. Las variables df_partidos, etc., facilitan la lectura de las relaciones posteriores.

    originales = {}

    for nombre in archivos:
        originales[nombre] = pd.read_csv(
            carpeta_salida / nombre, sep=",", encoding="utf-8-sig"
        )

    # Referencias a los archivos que aportan las columnas solicitadas.
    df_partidos = originales["matches_mundial2026.csv"]
    df_eventos = originales["2026match_register.csv"]
    df_plantillas = originales["2026squads_and_players.csv"]
    df_estadisticas = originales["2026player_stats.csv"]
    df_selecciones = originales["2026nationalteams.csv"]
    df_estadios = originales["worldcup_venues.csv"]
    df_rondas = originales["tournament_stages.csv"]
    df_arbitros = originales["index_referees.csv"]

    # ### 1.4. Explorar todos los archivos
    # El bucle muestra las primeras filas, dimensiones, columnas, tipos, nulos y cantidad de duplicados

    for nombre in originales:
        df = originales[nombre]
        print("\nARCHIVO:", nombre)
        print(df.head())
        print("Tamaño:", df.shape)
        print("Columnas:", df.columns)
        df.info()
        print("Nulos:", df.isna().sum())
        print("Duplicados:", df.duplicated().sum())


    return (df_partidos, df_eventos, df_plantillas, df_estadisticas, df_selecciones, df_estadios, df_rondas, df_arbitros)

'''
1. Importación y exploración inicial ----------------------------------------------------

El primer problema fue que los CSV originales no utilizaban todos el mismo separador, ya que algunos empleaban comas y otros puntos y coma.
Para resolverlo, lo que hicimos fue identificar el separador de cada archivo y genera una copia con comas, 
conservando los originales sin modificar. De esta manera conseguimos unificar el formato con el que trabajamos.

Posteriormente, realizamos una exploración inicial, para conocer la estructura, los tipos de datos y los posibles problemas de cada archivo.
Esta exploración nos permitió identificar desde el principio valores ausentes, registros duplicados y la necesidad de relacionar información distribuida entre diferentes tablas.

'''