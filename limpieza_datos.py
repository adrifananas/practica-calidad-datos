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