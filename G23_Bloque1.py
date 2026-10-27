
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
def crear_dataframes(df_partidos, df_eventos, df_plantillas, df_estadisticas, df_selecciones, df_estadios, df_rondas, df_arbitros):
    # ## 2. Crear los tres DataFrames
    # Se seleccionan los datos del archivo base de cada tabla. copy() permite trabajar sin modificar el original.

    partidos = df_partidos[[
        "match_id", "date", "home_score", "away_score",
        "home_penalty_score", "away_penalty_score"
    ]].copy()

    jugadores = df_plantillas[[
        "player_name", "club_team", "caps", "position", "market_value_eur"
    ]].copy()

    eventos = df_eventos[[
        "event_id", "minute", "match_id", "event_type"
    ]].copy()

    # ### 4A. Limpieza mínima de claves antes de completar el apartado 3
    # Este bloque adelanta una parte del apartado 4 porque map necesita índices de consulta únicos. Solo seleccionamos los campos necesarios, eliminamos filas idénticas en consultas y excluimos claves ausentes de esas consultas. No borramos filas de las tablas finales ni imputamos valores. Un mismo ID con datos distintos provoca una parada para revisar la contradicción; no elegimos arbitrariamente una fila.

    # ### 4A.1. Recuperar nombres truncados
    # En la plantilla hay siete nombres iguales a Mc. Las estadísticas contienen los nombres completos para esos mismos IDs. Corregimos únicamente esos casos por player_id, sin cambiar otros nombres. Reparamos una copia de la plantilla sin escribir en el CSV original. Es decir, si dos personas tienen IDs y selecciones distintos: se conservan ambas.

    df_plantillas = df_plantillas.copy()
    nombres_estadisticas = df_estadisticas.set_index("player_id")["player_name"]
    truncados = df_plantillas["player_name"] == "Mc"
    print("Nombres truncados recuperados:", truncados.sum())
    df_plantillas.loc[truncados, "player_name"] = df_plantillas.loc[truncados, "player_id"].map(nombres_estadisticas)
    # Actualizamos la tabla base antes de establecer su índice definitivo.
    jugadores["player_name"] = df_plantillas["player_name"]

    # Tablas auxiliares independientes: no modifican los DataFrames de entrada.
    consultas = [
        ("selecciones", df_selecciones, "team_id", ["team_id", "team_name"]),
        ("estadios", df_estadios, "venue_id", ["venue_id", "stadium_name", "city", "country"]),
        ("rondas", df_rondas, "stage_id", ["stage_id", "stage_name"]),
        ("arbitros", df_arbitros, "referee_id", ["referee_id", "name"]),
        ("plantillas", df_plantillas, "player_id", ["player_id", "player_name"]),
        ("estadisticas", df_estadisticas, "player_id", ["player_id", "matches_played", "minutes_played", "goals", "assists", "shots", "yellow_cards", "red_cards", "saves", "goals_conceded", "average_rating"])
    ]
    auxiliares = {}
    for nombre, tabla, clave, columnas in consultas:
        consulta = tabla[columnas].copy()
        antes = len(consulta)
        consulta = consulta.drop_duplicates()
        print(nombre, "filas idénticas retiradas de la consulta:", antes - len(consulta))
        print("Claves ausentes excluidas de la consulta:", consulta[clave].isna().sum())
        consulta = consulta.dropna(subset=[clave])
        if consulta[clave].duplicated().sum() > 0:
            print(consulta.loc[consulta[clave].duplicated(keep=False)])
            raise ValueError("ID con datos distintos en " + nombre + ": revisar antes de continuar")
        auxiliares[nombre] = consulta.set_index(clave)

    selecciones = auxiliares["selecciones"]
    estadios = auxiliares["estadios"]
    rondas = auxiliares["rondas"]
    arbitros = auxiliares["arbitros"]
    plantillas = auxiliares["plantillas"]
    estadisticas = auxiliares["estadisticas"]

    # ### 3.2. Completar partidos
    # map busca el ID del partido en el índice de la tabla auxiliar y devuelve el dato correspondiente.

    partidos["ronda"] = df_partidos["stage_id"].map(rondas["stage_name"])
    partidos["estadio"] = df_partidos["venue_id"].map(estadios["stadium_name"])
    partidos["ciudad_partido"] = df_partidos["venue_id"].map(estadios["city"])
    partidos["pais_partido"] = df_partidos["venue_id"].map(estadios["country"])
    partidos["seleccion_local"] = df_partidos["home_team_id"].map(selecciones["team_name"])
    partidos["seleccion_visitante"] = df_partidos["away_team_id"].map(selecciones["team_name"])
    partidos["arbitro_partido"] = df_partidos["referee_id"].map(arbitros["name"])

    partidos["prorroga"] = df_partidos["result_type"].map({
        "Regular": "NO", "AET": "SI", "Penalties": "SI"
    })

    # El enunciado pide cero si no se disputó una tanda de penaltis.
    sin_tanda = (df_partidos["result_type"] == "Regular") | (df_partidos["result_type"] == "AET")
    partidos.loc[sin_tanda, "home_penalty_score"] = 0
    partidos.loc[sin_tanda, "away_penalty_score"] = 0

    partidos = partidos.rename(columns={
        "match_id": "index_partido",
        "date": "fecha_partido",
        "home_score": "marcador_local",
        "away_score": "marcador_visitante",
        "home_penalty_score": "penalty_local",
        "away_penalty_score": "penalty_visitante"
    })

    partidos = partidos.set_index("index_partido")
    partidos = partidos[[
        "fecha_partido", "ronda", "estadio", "ciudad_partido", "pais_partido",
        "seleccion_local", "seleccion_visitante", "marcador_local",
        "marcador_visitante", "prorroga", "penalty_local", "penalty_visitante",
        "arbitro_partido"
    ]]
    print(partidos.head())

    # ### 3.3. Completar jugadores
    # Consultamos las estadísticas por player_id, porque los nombres no están escritos igual en todos los archivos.
    # El diccionario relaciona cada nombre final con la columna del archivo de estadísticas. El bucle evita escribir diez veces la misma operación.

    jugadores["seleccion_nacional"] = df_plantillas["team_id"].map(selecciones["team_name"])
    columnas_estadisticas = {
        "partidos_jugados": "matches_played",
        "minutos_jugados": "minutes_played",
        "goles": "goals",
        "asistencias": "assists",
        "tiros": "shots",
        "tarjetas_amarillas": "yellow_cards",
        "tarjetas_rojas": "red_cards",
        "paradas": "saves",
        "goles_concedidos": "goals_conceded",
        "calificacion_media": "average_rating"
    }

    for columna in columnas_estadisticas:
        origen = columnas_estadisticas[columna]
        jugadores[columna] = df_plantillas["player_id"].map(estadisticas[origen])

    jugadores = jugadores.rename(columns={
        "player_name": "nombre_jugador", "club_team": "club_jugador",
        "caps": "partidos_seleccion", "position": "posicion",
        "market_value_eur": "valor_mercado"
    })
    jugadores = jugadores.set_index("nombre_jugador")
    jugadores = jugadores[[
        "seleccion_nacional", "club_jugador", "partidos_seleccion", "posicion",
        "valor_mercado", "partidos_jugados", "minutos_jugados", "goles",
        "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas",
        "paradas", "goles_concedidos", "calificacion_media"
    ]]
    print(jugadores.head())

    # ### 3.4. Completar eventos
    # Conservamos todas las filas, incluidos los minutos incorrectos, los nulos y los duplicados.

    eventos["nombre_jugador"] = df_eventos["player_id"].map(plantillas["player_name"])
    eventos["seleccion_evento"] = df_eventos["team_id"].map(selecciones["team_name"])
    eventos = eventos.rename(columns={
        "event_id": "index_evento", "minute": "minuto_evento",
        "match_id": "index_partido", "event_type": "tipo_evento"
    })
    eventos = eventos.set_index("index_evento")
    eventos = eventos[[
        "minuto_evento", "index_partido", "nombre_jugador",
        "tipo_evento", "seleccion_evento"
    ]]
    print(eventos.head())

    # ### 3.5. Asignar los tipos
    # "Int64" es el nombre del tipo entero que permite conservar nulos: int no los admite. "string" conserva texto y nulos sin convertir estos últimos en la palabra "nan".
    # Las fechas quedan provisionalmente como texto porque el apartado 6 pide reconstruirlas con expresiones regulares. Los valores de mercado conservan la escala del archivo, sin convertir unidades.
    # Las listas agrupan columnas por tabla y tipo. Los bucles aplican la misma conversión a todo el grupo.

    # Convertimos por grupos, sin repetir el mismo bucle para cada tabla.
    enteros = [
        (partidos, ['marcador_local', 'marcador_visitante', 'penalty_local', 'penalty_visitante']),
        (jugadores, ['partidos_seleccion', 'partidos_jugados', 'minutos_jugados', 'goles', 'asistencias', 'tiros', 'tarjetas_amarillas', 'tarjetas_rojas', 'paradas', 'goles_concedidos']),
        (eventos, ['minuto_evento', 'index_partido'])
    ]

    for tabla, columnas in enteros:
        for columna in columnas:
            tabla[columna] = pd.to_numeric(tabla[columna]).astype("Int64")

    for columna in ["valor_mercado", "calificacion_media"]:
        jugadores[columna] = pd.to_numeric(jugadores[columna])

    textos = [
        (partidos, ['fecha_partido', 'ronda', 'estadio', 'ciudad_partido', 'pais_partido', 'seleccion_local', 'seleccion_visitante', 'prorroga', 'arbitro_partido']),
        (jugadores, ['seleccion_nacional', 'club_jugador', 'posicion']),
        (eventos, ['nombre_jugador', 'tipo_evento', 'seleccion_evento'])
    ]

    for tabla, columnas in textos:
        for columna in columnas:
            tabla[columna] = tabla[columna].astype("string")

    # ### 3.6. Revisar la estructura final
    # Deben aparecer 13 columnas en partidos, 15 en jugadores y 5 en eventos. El índice no cuenta como columna. La limpieza y el resto de apartados siguen pendientes.

    print("Partidos:", partidos.shape)
    print("Jugadores:", jugadores.shape)
    print("Eventos:", eventos.shape)

    print(partidos.info())
    print(jugadores.info())
    print(eventos.info())


    return partidos, jugadores, eventos

'''

2. Construcción de los tres DataFrames ----------------------------------------------------

Una de las principales inconvenientes fue que la información necesaria para construir cada DataFrame no se encontraba en un único archivo.
Por ejemplo, los datos de los partidos estaban repartidos entre tablas de partidos, estadios, selecciones, rondas y árbitros. 
Lo mismo ocurría con los jugadores, cuyos datos personales y estadísticas procedían de fuentes diferentes.
Para relacionar correctamente esta información, utilizamos los identificadores comunes de cada tabla y la función map().

Antes de realizar estas correspondencias, tuvimos que comprobar que las claves de las tablas auxiliares fueran únicas. 
Eliminamos duplicados idénticos y descartamos claves ausentes de las consultas, evitando asignaciones ambiguas.

También detectamos nombres de jugadores truncados, como los registros que aparecían únicamente como «Mc». 
En estos casos recuperamos el nombre completo utilizando el identificador del jugador y otra fuente que contenía la información correcta.

Algo que nos dimos cuenta, a destacar, es que los identificadores son más fiables que los nombres para relacionar registros, ya que pueden existir jugadores con el mismo nombre o diferencias en su escritura.

'''

'''

3. Selección de columnas y tipos de datos ----------------------------------------------------

Una vez relacionadas las fuentes, seleccionamos solo las columnas requeridas y adaptamos sus nombres a los indicados en el enunciado.

También convertimos las variables a sus tipos correspondientes.

Para las columnas enteras que podían contener valores ausentes utilizamos el tipo Int64 de Pandas, que permite conservarlos sin transformar toda la columna en números decimales.

Las fechas se mantuvieron inicialmente como texto, ya que necesitaban un tratamiento específico mediante expresiones regulares.

'''

def limpiar_datos(partidos, jugadores, eventos):
    # ## 4B. Limpieza posterior: duplicados exactos y revisión de nulos
    # Tras construir las tablas, eliminamos únicamente registros idénticos, incluyendo el índice en la comparación. No basta con tabla.drop_duplicates() porque ignoraría el índice y podría borrar eventos distintos con el mismo contenido. Conservamos IDs repetidos con información distinta para revisión. Los nulos se cuentan, pero no se rellenan ni se eliminan: las imputaciones se reservan para el apartado 7 y los minutos anómalos para el 5. La limpieza general continúa en 4C y 4D.

    tablas = {"partidos": partidos, "jugadores": jugadores, "eventos": eventos}
    for nombre, tabla in tablas.items():
        antes = len(tabla)
        indice = tabla.index.name
        tabla = tabla.reset_index().drop_duplicates().set_index(indice)
        tablas[nombre] = tabla
        print("\n", nombre, "duplicados exactos retirados:", antes - len(tabla))
        print("Índices repetidos pendientes de revisar:", tabla.index.duplicated().sum())
        print("Nulos pendientes:")
        print(tabla.isna().sum())

    partidos = tablas["partidos"]
    jugadores = tablas["jugadores"]
    eventos = tablas["eventos"]

    # ## 4C. Tratamiento justificado de nulos y anomalías generales
    # - Eventos completamente vacíos: se excluyen porque no identifican partido, jugador, selección, tipo ni minuto. Esto es distinto de un evento válido cuyo único dato ausente sea el minuto; estos últimos se conservan para el apartado 7. Guardamos los excluidos en una variable para poder revisarlos.
    # - Jugadores con cero minutos: las estadísticas de acciones ausentes se convierten en cero. No se inventa una calificación: queda pendiente del apartado 7.
    # - Paradas y goles concedidos: los nulos de jugadores de campo se conservan como no aplicables. Solo los porteros sin participación reciben cero si falta su estadística.
    # - Valor de mercado y calificación: se conservan sus nulos para las técnicas del apartado 7.
    # - Árbitro ausente: se conserva el partido y el nulo porque falta el ID en la fuente; no hay una correspondencia fiable para recuperarlo.
    # - Homónimos: se mantienen; un nombre repetido no prueba que sea la misma persona.
    # - Valores fuera de dominios numéricos inequívocos: se marcan como ausentes en copias de trabajo y se conserva su valor original en el diagnóstico. Los valores altos pero posibles no se eliminan mediante límites arbitrarios ni por IQR.
    # - Minutos y tipos de eventos y fechas: su tratamiento se reserva expresamente para 5 y 6.

    # Solo filas sin ningún dato, no eventos válidos sin minuto.
    eventos_vacios = eventos.loc[eventos.isna().all(axis=1)].copy()
    eventos = eventos.dropna(how="all").copy()
    print("Eventos sin ningún dato excluidos:", len(eventos_vacios))

    sin_participacion = jugadores["minutos_jugados"] == 0
    acciones = ["goles", "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas"]
    for columna in acciones:
        completar = sin_participacion & jugadores[columna].isna()
        print(columna, "ceros por ausencia de participación:", completar.sum())
        jugadores.loc[completar, columna] = 0

    portero_sin_participacion = sin_participacion & (jugadores["posicion"] == "GK")
    for columna in ["paradas", "goles_concedidos"]:
        completar = portero_sin_participacion & jugadores[columna].isna()
        jugadores.loc[completar, columna] = 0

    # Diagnóstico reproducible: conservamos los valores incorrectos antes de tratarlos.
    anomalias_generales = {}
    no_negativos = [
        ("partidos", partidos, ["marcador_local", "marcador_visitante", "penalty_local", "penalty_visitante"]),
        ("jugadores", jugadores, ["partidos_seleccion", "valor_mercado", "partidos_jugados", "minutos_jugados", "goles", "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas", "paradas", "goles_concedidos"])
    ]
    for nombre, tabla, columnas in no_negativos:
        for columna in columnas:
            incorrectos = tabla[columna] < 0
            anomalias_generales[nombre + ":" + columna] = tabla.loc[incorrectos, [columna]].copy()
            tabla.loc[incorrectos, columna] = pd.NA

    fuera_escala = (jugadores["calificacion_media"] < 0) | (jugadores["calificacion_media"] > 10)
    anomalias_generales["calificacion_fuera_0_10"] = jugadores.loc[fuera_escala, ["calificacion_media"]].copy()
    jugadores.loc[fuera_escala, "calificacion_media"] = float("nan")

    for nombre in anomalias_generales:
        print(nombre, "valores fuera del dominio:", len(anomalias_generales[nombre]))

    # ### 4D. Verificación y límites del resultado
    # Acciones realizadas en el apartado 4: eliminar duplicados exactos y registros vacíos, recuperar nombres de una fuente del mismo jugador, distinguir ceros estructurales de datos desconocidos y no aplicables, conservar homónimos y extremos sin evidencia de error. No significa que todos los nulos desaparezcan. Las tandas con cifras altas se muestran para revisión, pero una cifra elevada no permite reconstruir el resultado correcto. El archivo alternativo de partidos contiene registros de otros años y no se usa para inventar el árbitro de 2026.

    print("Homónimos conservados:")
    print(jugadores.loc[jugadores.index.duplicated(keep=False), ["seleccion_nacional", "club_jugador", "posicion"]])
    print("Partidos sin árbitro conocido:")
    print(partidos.loc[partidos["arbitro_partido"].isna()])
    print("Tandas con cifras altas para revisión, sin corrección arbitraria:")
    print(partidos.loc[(partidos["penalty_local"] > 10) | (partidos["penalty_visitante"] > 10), ["penalty_local", "penalty_visitante"]])
    for nombre, tabla in [("partidos", partidos), ("jugadores", jugadores), ("eventos", eventos)]:
        print("\n", nombre, tabla.shape)
        print(tabla.isna().sum())
        print(tabla.describe())


    return partidos, jugadores, eventos

'''
4. Limpieza general: duplicados, nulos y anomalías ----------------------------------------------------

Aquí, encontramos diferentes situaciones que no podían resolverse aplicando una única regla de limpieza.

Primero, eliminamos los registros exactamente duplicados, teniendo en cuenta también sus identificadores. pero,
mantuvimos aquellos registros que compartían nombre pero correspondían a jugadores distintos, porque un nombre repetido no implica necesariamente un duplicado.

Respecto a los valores ausentes, distinguimos varias situaciones:

    i) Ausencias que podían interpretarse como cero (ej: estadísticas de jugadores que no habían jugado ningún minuto)

    ii) Ausencias que no eran aplicables (ej: las estadísticas específicas de porteros en jugadores de otras posiciones)

    iii) Ausencias de información desconocida (ej: determinados árbitros o datos de jugadores para los que no existía una referencia fiable)

También identificamos valores numéricos fuera de los dominios permitidos, como cifras negativas en variables que no pueden tomar valores inferiores a cero. En estos casos los marcamos como ausentes cuando no podíamos reconstruir el dato correcto.

Algo que hicimos fue que no eliminamos ni modificamos automáticamente todos los valores extremos, puesto que un dato poco habitual no es necesariamente está mal.

'''

def limpiar_eventos(eventos):
    # ### 5. Valores anómalos en eventos
    # Primero graficamos para observar la distribución de los datos, y casi de inmediato podemos observar los valores atípicos en el gráfico de caja.
    # Posteriormente fijamos un rango razonable y eliminamos los valores que se salían de dicho rango. Establecemos un intervalo de 0 a 130 minutos como criterio de depuración, teniendo en cuenta la duración habitual de un partido y la posibilidad de prórroga y tiempo añadido. Conservamos los minutos nulos porque se imputarán posteriormente. El límite superior es una aproximación y podría excluir eventos excepcionales válidos.
    # Finalmente fusionamos dos tipos de eventos que representaban uno mismo.

    import pandas as pd
    import matplotlib.pyplot as plt

    # Hacemos una copia para el análisis gráfico
    eventos_graficos = eventos.copy()

    # Convertimos los minutos a numérico
    eventos_graficos["minuto_num"] = pd.to_numeric(
        eventos_graficos["minuto_evento"],
        errors="coerce"
    )


    # --------------------------------------------------
    # 1. HISTOGRAMA DE MINUTOS
    # --------------------------------------------------

    print(plt.figure(figsize=(10, 5)))

    plt.hist(
        eventos_graficos["minuto_num"].dropna(),
        bins=30,
        edgecolor="black"
    )

    print(plt.title("Distribución de los minutos de los eventos"))
    print(plt.xlabel("Minuto"))
    print(plt.ylabel("Frecuencia"))

    print(plt.show())


    # --------------------------------------------------
    # 2. BOXPLOT DE MINUTOS
    # --------------------------------------------------

    print(plt.figure(figsize=(10, 4)))

    plt.boxplot(
        eventos_graficos["minuto_num"].dropna(),
        vert=False
    )

    print(plt.title("Boxplot de los minutos de los eventos"))
    print(plt.xlabel("Minuto"))

    print(plt.show())


    # --------------------------------------------------
    # 3. FRECUENCIA POR TIPO DE EVENTO
    # --------------------------------------------------

    conteo_eventos = eventos_graficos["tipo_evento"].value_counts(
        dropna=False
    )

    print(plt.figure(figsize=(10, 5)))

    print(conteo_eventos.plot(kind="bar"))

    print(plt.title("Frecuencia por tipo de evento"))
    print(plt.xlabel("Tipo de evento"))
    print(plt.ylabel("Número de registros"))
    print(plt.xticks(rotation=45, ha="right"))
    print(plt.tight_layout())

    print(plt.show())


    # --------------------------------------------------
    # 4. RESUMEN NUMÉRICO
    # --------------------------------------------------

    print(eventos_graficos["minuto_num"].describe())

    print("\nTipos de evento:")
    print(eventos_graficos["tipo_evento"].value_counts(dropna=False))

    minutos_anomalos = eventos_graficos[
        eventos_graficos["minuto_num"].notna()
        & (
            (eventos_graficos["minuto_num"] < 0)
            | (eventos_graficos["minuto_num"] > 130)
        )
    ]

    minutos_anomalos[
        ["minuto_evento", "index_partido", "tipo_evento"]
    ].sort_values("minuto_evento")

    eventos_limpios = eventos_graficos[
        eventos_graficos["minuto_num"].isna()
        | (
            (eventos_graficos["minuto_num"] >= 0)
            & (eventos_graficos["minuto_num"] <= 130)
        )
    ].copy()

    print("Antes:", len(eventos))
    print("Después:", len(eventos_limpios))
    print("Eliminados:", len(eventos) - len(eventos_limpios))

    print(eventos_limpios["tipo_evento"].value_counts(dropna=False))

    # Unificamos las categorías Review VAR y VAR Review, ya que representan el mismo tipo de evento con distinta denominación. De esta forma evitamos contabilizarlas como categorías diferentes en los análisis posteriores.

    eventos_limpios["tipo_evento"] = eventos_limpios["tipo_evento"].replace({
        "Review VAR": "VAR Review"
    })

    print(eventos_limpios["tipo_evento"].value_counts(dropna=False))

    # Conservamos en la tabla final los eventos depurados y sus cinco columnas originales.
    eventos = eventos_limpios.drop(columns=["minuto_num"]).copy()


    return eventos, eventos_limpios

'''
5. Detección y tratamiento de anomalías en eventos  ----------------------------------------------------

El análisis de los eventos nos permitió ver uno de las principales anomalías ->  minutos negativos o minutos excesivamente elevados, algunos inlcuso cerca del minuto 1.000.

Para identificarlos utilizamos gráficos de distribución, diagramas de caja y estadísticas descriptivas.

A partir de este análisis establecimos como criterio de limpieza conservar los eventos cuyos minutos estuvieran comprendidos entre 0 y 130, considerando la duración habitual de un partido, 
la prórroga y el tiempo añadido. Los registros con minutos fuera de ese intervalo se eliminaron, mientras que los minutos ausentes se conservaron para su posterior imputación.

Sin embargo, este límite es una aproximación que hicimos de limpieza y no una regla universal para todos los partidos.

También encontramos categorías que representaban un mismo acontecimiento, pero estaban escritas de forma diferente. 
Concretamente, unificamos Review VAR y VAR Review, evitando que se contabilizaran como eventos distintos.

El objetivo de esta fase fue eliminar registros claramente incompatibles con el análisis y homogeneizar las categorías sin perder información válida.
'''

def normalizar_fechas(partidos):
    # 6. Fechas homogéneas. 
    # Utilizamos expresiones regulares para identificar los distintos formatos de fecha presentes en el dataset y convertirlos a una representación homogénea. Conservamos como valores ausentes las fechas que no podamos interpretar de forma fiable, evitando asignar fechas incorrectas.
    # las fechas numéricas ambiguas que admiten dos interpretaciones necesitan una regla contrastada con la fuente. La expresión regular por sí sola no permite saber cuál es la correcta.


    import re

    meses_es = {
        "enero": 1,
        "febrero": 2,
        "marzo": 3,
        "abril": 4,
        "mayo": 5,
        "junio": 6,
        "julio": 7,
        "agosto": 8,
        "septiembre": 9,
        "octubre": 10,
        "noviembre": 11,
        "diciembre": 12
    }


    def procesar_fecha(fecha):
    
        if pd.isna(fecha) or str(fecha).strip() == "":
            return pd.Series(["Sin fecha", pd.NaT])

        fecha = str(fecha).strip()
        fecha_lower = fecha.lower()

        # 1. ISO: 2026-06-13T19:00:00Z
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", fecha):
            return pd.Series([
                "YYYY-MM-DDTHH:MM:SSZ",
                pd.to_datetime(fecha[:10], format="%Y-%m-%d", errors="coerce")
            ])

        # 2. Compacta: 20260614
        elif re.fullmatch(r"\d{8}", fecha):
            return pd.Series([
                "YYYYMMDD",
                pd.to_datetime(fecha, format="%Y%m%d", errors="coerce")
            ])

        # 3. Con puntos: 14.06.2026
        elif re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{4}", fecha):
            return pd.Series([
                "DD.MM.YYYY",
                pd.to_datetime(fecha, format="%d.%m.%Y", errors="coerce")
            ])

        # 4. Formato americano con guiones: 06-15-2026
        elif re.fullmatch(r"\d{1,2}-\d{1,2}-\d{4}", fecha):
            return pd.Series([
                "MM-DD-YYYY",
                pd.to_datetime(fecha, format="%m-%d-%Y", errors="coerce")
            ])

        # 5. 13-jun-26
        elif re.fullmatch(r"\d{1,2}-[A-Za-z]{3}-\d{2}", fecha):
            return pd.Series([
                "DD-MMM-YY",
                pd.to_datetime(fecha, format="%d-%b-%y", errors="coerce")
            ])

        # 6. 12 June 2026
        elif re.fullmatch(r"\d{1,2}\s+[A-Za-z]+\s+\d{4}", fecha):
            return pd.Series([
                "DD Month YYYY",
                pd.to_datetime(fecha, format="%d %B %Y", errors="coerce")
            ])

        # 7. June 13, 2026
        elif re.fullmatch(r"[A-Za-z]+\s+\d{1,2},\s+\d{4}", fecha):
            return pd.Series([
                "Month DD, YYYY",
                pd.to_datetime(fecha, format="%B %d, %Y", errors="coerce")
            ])

        # 8. Jun 14 2026
        elif re.fullmatch(r"[A-Za-z]{3}\s+\d{1,2}\s+\d{4}", fecha):
            return pd.Series([
                "MMM DD YYYY",
                pd.to_datetime(fecha, format="%b %d %Y", errors="coerce")
            ])

        # 9. 14 de junio de 2026
        elif re.fullmatch(
            r"\d{1,2}\s+de\s+[a-záéíóú]+\s+de\s+\d{4}",
            fecha_lower
        ):
            partes = re.fullmatch(
                r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})",
                fecha_lower
            )

            dia = int(partes.group(1))
            mes = meses_es.get(partes.group(2))
            anio = int(partes.group(3))

            if mes:
                fecha_final = pd.to_datetime(f"{anio:04d}-{mes:02d}-{dia:02d}", format="%Y-%m-%d", errors="coerce")
            else:
                fecha_final = pd.NaT

            return pd.Series([
                "DD de mes de YYYY",
                fecha_final
            ])

        # 10. Fechas con /: DD/MM/YYYY o MM/DD/YYYY
        elif re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", fecha):

            a, b, anio = map(int, fecha.split("/"))

            # Si el primer número es > 12,
            # obligatoriamente es el día
            if a > 12:
                dia = a
                mes = b
                patron = "DD/MM/YYYY"

            # Si el segundo número es > 12,
            # obligatoriamente es el día
            elif b > 12:
                mes = a
                dia = b
                patron = "MM/DD/YYYY"

            # En este dataset el Mundial ocurre en junio/julio.
            # Si el segundo valor es 6 o 7, asumimos DD/MM.
            elif b in [6, 7] and a not in [6, 7]:
                dia = a
                mes = b
                patron = "DD/MM/YYYY"

            # Si el primero es 6 o 7, asumimos MM/DD.
            elif a in [6, 7] and b not in [6, 7]:
                mes = a
                dia = b
                patron = "MM/DD/YYYY"

            else:
                return pd.Series([
                    "Fecha ambigua",
                    pd.NaT
                ])

            try:
                fecha_final = pd.Timestamp(anio, mes, dia)
            except ValueError:
                fecha_final = pd.NaT

            return pd.Series([
                patron,
                fecha_final
            ])

        else:
            return pd.Series([
                "Formato no identificado",
                pd.NaT
            ])

    partidos[["patron_fecha", "fecha_partido_homogenea"]] = (
        partidos["fecha_partido"].apply(procesar_fecha)
    )

    print(partidos["patron_fecha"].value_counts(dropna=False))

    print(partidos["fecha_partido_homogenea"].isna().sum())

    # Comprobamos qué fechas necesitan revisión antes de eliminar las columnas auxiliares.
    fechas_pendientes = partidos.loc[partidos["fecha_partido_homogenea"].isna(), ["fecha_partido", "patron_fecha"]]
    print("Fechas ambiguas o inválidas:", len(fechas_pendientes))
    print(fechas_pendientes.to_string())

    partidos["fecha_partido_homogenea"] = (
        partidos["fecha_partido_homogenea"]
        .dt.strftime("%d/%m/%Y")
    )

    # Dejar fecha_partido como fecha real de Pandas
    partidos["fecha_partido"] = pd.to_datetime(
        partidos["fecha_partido_homogenea"],
        format="%d/%m/%Y",
        errors="coerce"
    )

    # Eliminar columnas auxiliares
    partidos = partidos.drop(
        columns=["patron_fecha", "fecha_partido_homogenea"]
    )


    return partidos

'''
6. Normalización de fechas mediante expresiones regulares ----------------------------------------------------

Otro problema importante fue la existencia de numerosos formatos de fecha dentro del mismo dataset.

Encontramos fechas con guiones, barras, puntos, formatos compactos, nombres de meses y representaciones ISO. Para resolverlo, utilizamos expresiones regulares.

La mayor dificultad apareció con las fechas numéricas ambiguas (ej: 06/07/2026 puede interpretarse de forma distinta según se utilice el formato día/mes/año o mes/día/año)
y para reducir estas ambigüedades, incorporamos reglas basadas en el contexto temporal del Mundial. De esta forma, cuando no era posible determinar una interpretación suficientemente fiable, mantuvimos la fecha como ausente en lugar de asignarle una incorrecta.

Finalmente, conseguimos unificar las fechas reconocidas en una única columna de tipo fecha.

'''

def imputar_valores(jugadores, eventos_limpios):
    # 7. Imputamos datos faltantes con distintas técnicas
    # Separamos los porteros de los jugadores de campo porque su rendimiento se mide mediante estadísticas diferentes. Para los jugadores de campo utilizamos goles y asistencias, mientras que para los porteros empleamos paradas y goles concedidos. En ambos casos incorporamos tarjetas amarillas y rojas. Así, construimos modelos de regresión adaptados a cada posición.

    print(jugadores["valor_mercado"].isna().sum())

    faltantes_valor = jugadores["valor_mercado"].isna()

    jugadores["valor_mercado"] = jugadores["valor_mercado"].fillna(
        jugadores.groupby("seleccion_nacional")["valor_mercado"].transform("mean")
    )

    jugadores[faltantes_valor][
        ["seleccion_nacional", "valor_mercado"]
    ]

    print(jugadores.head())

    variables_campo = [
        "calificacion_media",
        "goles",
        "asistencias",
        "tarjetas_amarillas",
        "tarjetas_rojas"
    ]

    variables_porteros = [
        "calificacion_media",
        "paradas",
        "goles_concedidos",
        "tarjetas_amarillas",
        "tarjetas_rojas"
    ]

    print("Correlaciones - jugadores de campo:")
    print(
        jugadores.loc[jugadores["posicion"] != "GK", variables_campo]
        .corr()["calificacion_media"]
        .sort_values(ascending=False)
    )

    print("\nCorrelaciones - porteros:")
    print(
        jugadores.loc[jugadores["posicion"] == "GK", variables_porteros]
        .corr()["calificacion_media"]
        .sort_values(ascending=False)
    )

    from sklearn.linear_model import LinearRegression
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline

    # Guardamos cuáles estaban originalmente vacíos
    calificacion_faltante = jugadores["calificacion_media"].isna()


    # --------------------------------------------------
    # 1. JUGADORES DE CAMPO
    # --------------------------------------------------

    variables_campo = [
        "goles",
        "asistencias",
        "tarjetas_amarillas",
        "tarjetas_rojas"
    ]

    es_campo = jugadores["posicion"] != "GK"

    entrenamiento_campo = (
        es_campo
        & jugadores["calificacion_media"].notna()
    )

    predecir_campo = (
        es_campo
        & jugadores["calificacion_media"].isna()
    )

    modelo_campo = make_pipeline(
        SimpleImputer(strategy="median"),
        LinearRegression()
    )

    modelo_campo.fit(
        jugadores.loc[entrenamiento_campo, variables_campo],
        jugadores.loc[entrenamiento_campo, "calificacion_media"]
    )

    jugadores.loc[predecir_campo, "calificacion_media"] = modelo_campo.predict(
        jugadores.loc[predecir_campo, variables_campo]
    )


    # --------------------------------------------------
    # 2. PORTEROS
    # --------------------------------------------------

    variables_porteros = [
        "paradas",
        "goles_concedidos",
        "tarjetas_amarillas",
        "tarjetas_rojas"
    ]

    es_portero = jugadores["posicion"] == "GK"

    entrenamiento_porteros = (
        es_portero
        & jugadores["calificacion_media"].notna()
    )

    predecir_porteros = (
        es_portero
        & jugadores["calificacion_media"].isna()
    )

    modelo_porteros = make_pipeline(
        SimpleImputer(strategy="median"),
        LinearRegression()
    )

    modelo_porteros.fit(
        jugadores.loc[entrenamiento_porteros, variables_porteros],
        jugadores.loc[entrenamiento_porteros, "calificacion_media"]
    )

    jugadores.loc[predecir_porteros, "calificacion_media"] = modelo_porteros.predict(
        jugadores.loc[predecir_porteros, variables_porteros]
    )

    print("Faltantes antes:", calificacion_faltante.sum())
    print("Faltantes después:", jugadores["calificacion_media"].isna().sum())

    jugadores.loc[
        calificacion_faltante,
        [
            "seleccion_nacional",
            "posicion",
            "goles",
            "asistencias",
            "paradas",
            "goles_concedidos",
            "calificacion_media"
        ]
    ]

    # Revisamos las predicciones fuera de la escala 0–10 sin alterar calificaciones observadas.
    fuera_escala = calificacion_faltante & ~jugadores["calificacion_media"].between(0, 10) & jugadores["calificacion_media"].notna()
    print("Predicciones fuera de 0–10:", fuera_escala.sum())
    print(jugadores.loc[fuera_escala, ["posicion", "calificacion_media"]].to_string())

    # Comprobamos que los minutos conocidos estén ordenados dentro de cada partido.
    orden_minutos = eventos_limpios.groupby("index_partido")["minuto_evento"].apply(
        lambda serie: pd.to_numeric(serie, errors="coerce").dropna().is_monotonic_increasing
    )
    print("Partidos con minutos conocidos desordenados:", (~orden_minutos).sum())
    if not orden_minutos.all():
        raise ValueError("Debemos revisar el orden de los eventos antes de interpolar")

    # Realizamos la interpolación de los minutos dentro de cada partido por separado, evitando utilizar eventos de partidos distintos. Solo interpolamos los valores situados entre minutos conocidos, ya que los registros de los extremos no disponen de la información necesaria para aplicar esta técnica de forma fiable.

    # Asegurar que minuto_evento sea numérico
    eventos_limpios["minuto_evento"] = pd.to_numeric(
        eventos_limpios["minuto_evento"],
        errors="coerce"
    )

    # Guardar cuáles estaban originalmente vacíos
    minutos_faltantes = eventos_limpios["minuto_evento"].isna()

    print("Faltantes antes:", minutos_faltantes.sum())

    # Interpolación dentro de cada partido
    eventos_limpios["minuto_evento"] = (
        eventos_limpios.groupby("index_partido")["minuto_evento"]
        .transform(
            lambda x: x.interpolate(
                method="linear",
                limit_area="inside"
            )
        )
    )

    # Redondear únicamente los valores imputados
    eventos_limpios.loc[minutos_faltantes, "minuto_evento"] = (
        eventos_limpios.loc[minutos_faltantes, "minuto_evento"].round()
    )

    print(
        "Faltantes después:",
        eventos_limpios["minuto_evento"].isna().sum()
    )

    print(eventos_limpios.head())

    # Actualizamos el DataFrame que exportaremos con los minutos imputados.
    eventos = eventos_limpios.drop(columns=["minuto_num"], errors="ignore").copy()
    print("Minutos que siguen sin ambos vecinos conocidos:", eventos["minuto_evento"].isna().sum())
    print(eventos.loc[eventos["minuto_evento"].isna(), ["index_partido", "minuto_evento", "tipo_evento"]].to_string())


    return jugadores, eventos
'''
7. Imputación de valores ausentes ----------------------------------------------------

Aplicamos tres técnicas diferentes, dependiendo de la naturaleza de la variable.

    - Valor de mercado: imputación por la media.

        Para completar los valores de mercado ausentes, calculamos la media de los jugadores pertenecientes a la misma selección nacional.

        De esta forma, cada jugador recibe una estimación basada en su propio equipo, en lugar de utilizar una media general para todos los participantes. 
        No obstante, esta técnica no tiene en cuenta las diferencias individuales de valor entre jugadores.

    - Calificación media: imputación por regresión.

        Uilizamos modelos de regresión lineal para los valores ausentes.

        Separamos a los porteros de los jugadores de campo, porque sus estadísticas más representativas son distintas.

        En los jugadores de campo utilizamos goles, asistencias y tarjetas amarillas y rojas. En los porteros empleamos paradas, goles concedidos y tarjetas.
        
        Además, utilizamos imputación por mediana para las variables explicativas que presentaban valores ausentes, permitiendo que los modelos pudieran realizar las predicciones.

    - Minuto de evento: imputación por interpolación.
        
        Por último, utilizamos interpolación lineal para completar los minutos de los eventos, considerando únicamente los registros pertenecientes al mismo partido.

        Una dificultad importante fue que no todos los valores ausentes podían interpolarse. 
        Cuando un evento aparecía al principio o al final de la secuencia y no tenía valores conocidos a ambos lados, la interpolación no ofrecía información suficiente.

        Por esto, decidimos conservar esos minutos como ausentes en lugar de asignar valores arbitrarios.

        Esto explica que en el Excel final todavía puedan aparecer algunas celdas vacías: no todos los datos faltantes pueden recuperarse de forma fiable mediante las técnicas exigidas.
                
        
'''

def exportar_resultados(partidos, jugadores, eventos):
    # Validación explícita de las columnas solicitadas antes de generar ficheros.
    assert (partidos.shape[1], eventos.shape[1], jugadores.shape[1]) == (13, 5, 15), (
        f"Columnas inesperadas: partidos={partidos.shape[1]}, "
        f"eventos={eventos.shape[1]}, jugadores={jugadores.shape[1]}"
    )
    # ## 8. Comprobación final y exportación
    # Comprobamos las dimensiones, los tipos y los nulos que quedan después de los tratamientos. Mantenemos las decisiones pendientes visibles: árbitro desconocido, tiros no informados, tarjetas desconocidas, estadísticas de portería no aplicables y minutos sin ambos vecinos.
    # Exportamos exclusivamente partidos, eventos y jugadores, con 13, 5 y 15 columnas. Conservamos sus índices porque forman parte de la estructura solicitada. Creamos una carpeta de resultados para separar los Excel de las copias CSV y mantenemos los nombres exactos del enunciado. Si volvemos a ejecutar, los Excel generados se sustituyen; los CSV originales no se sobrescriben.
    # En Excel presentamos las fechas como dd/mmm/aa, conservando su tipo fecha.

    for nombre, tabla in [("partidos", partidos), ("eventos", eventos), ("jugadores", jugadores)]:
        print("\n", nombre, tabla.shape)
        print("Columnas:", list(tabla.columns))
        print("Tipos:", tabla.dtypes)
        print("Nulos restantes:", tabla.isna().sum())

    carpeta_resultados = Path("resultadosWC26")
    print(carpeta_resultados.mkdir(exist_ok=True))
    with pd.ExcelWriter(carpeta_resultados / "partidosWC26.xlsx", engine="openpyxl", datetime_format="DD/MMM/YY", date_format="DD/MMM/YY") as writer:
        partidos.to_excel(writer)
        # Aplicamos la presentación pedida manteniendo fechas reales en Excel.
        for fila in writer.sheets["Sheet1"].iter_rows(min_row=2, min_col=2, max_col=2):
            fila[0].number_format = "dd/mmm/yy"
    eventos.to_excel(carpeta_resultados / "eventosWC26.xlsx")
    jugadores.to_excel(carpeta_resultados / "jugadoresWC2026.xlsx")
    print("Excel guardados en:", carpeta_resultados)
'''
8. Exportación y organización final ----------------------------------------------------

Finalmente, exportamos los tres DataFrames a archivos Excel independientes con el formato indicado en el enunciado.

'''


def main():
    """Ejecuta las fases en el orden requerido por el enunciado."""
    fuentes = preparar_datos()
    partidos, jugadores, eventos = crear_dataframes(*fuentes)
    partidos, jugadores, eventos = limpiar_datos(partidos, jugadores, eventos)
    eventos, eventos_limpios = limpiar_eventos(eventos)
    partidos = normalizar_fechas(partidos)
    jugadores, eventos = imputar_valores(jugadores, eventos_limpios)
    exportar_resultados(partidos, jugadores, eventos)


if __name__ == "__main__":
    main()
