# Actividad 2 Planificación multiobjetivo de rutas de drones

Repositorio público: https://github.com/hectorjhg85-wq/actividad-2

El proyecto compara Branch and Bound, una heurística geométrica y recocido simulado. Cada ruta sale del hub, atiende todos los destinos una vez y vuelve al hub. Los tres objetivos son distancia, exposición a zonas sensibles y número de recargas.

## Ejecución

Necesitas Python 3.12. Desde esta carpeta ejecuta:

```text
python run.py
```

Solo se utiliza la biblioteca estándar. El comando genera los cuatro JSON, ejecuta cinco réplicas por algoritmo y mapa, valida todas las soluciones y escribe los resultados y gráficas SVG en resultados/. La búsqueda completa de N=10 requiere más tiempo que las demás pruebas. La ejecución puede tardar varios minutos, especialmente durante la medición de memoria.

Para ejecutar una instancia concreta:

```text
python run.py --instancia dataset/urbana_15.json
```

Cuando se ejecuta una sola instancia, sus resultados se guardan en resultados/urbana_15/ y se conservan los resultados del experimento completo. Puedes elegir otra carpeta con:

```text
python run.py --instancia dataset/urbana_15.json --salida resultados_prueba
```

Una ejecución completa sin --instancia actualiza los archivos de resultados/. Una carpeta indicada mediante --salida también puede reutilizarse y sus resultados se sustituyen.

Para cambiar los presupuestos:

```text
python run.py --presupuesto 10000 --presupuesto-pequeno 2000000 --iteraciones 5000
```

Para comprobar geometría, métricas, batería con un caso calculado a mano y BB frente a enumeración completa de cinco destinos:

```text
python comprobar.py
```

## Carpetas y resultados

- exact_bb/ implementa la búsqueda con poda.
- geo_heuristic/ construye rutas y aplica dos barridos 2-opt.
- metaheuristic/ mejora las rutas mediante recocido simulado.
- dataset/ contiene cuatro mapas JSON con 10, 15, 20 y 25 destinos y tres polígonos no-fly.
- resultados/resumen.csv recoge medias, desviaciones y pico de memoria.
- resultados/fronteras.json guarda las rutas de cada réplica, sus objetivos y semillas.
- resultados/entorno.json recoge la configuración utilizada.
- resultados/*.svg contiene las gráficas y el mapa. Los PNG incluidos se usan en la memoria y se corresponden con las mediciones entregadas. Se obtuvieron rasterizando los SVG, conservando sus proporciones. Para reproducir esa conversión se puede abrir el SVG en Inkscape y usar Archivo > Exportar > PNG. El programa genera las gráficas SVG sin instalar paquetes adicionales.

Los resultados existentes se sustituyen al ejecutar el experimento. Las mediciones de tiempo pueden variar entre equipos.

## Modelo y formato JSON

La instancia incluye hub y destinos como coordenadas [x,y], bateria como capacidad positiva, no_fly como lista de polígonos y sensibles como zonas rectangulares con peso de exposición. Se usan unidades abstractas. recarga_en vale todos_los_destinos: cada destino dispone de un punto de carga, y el vuelo empieza con la batería llena. Las recargas son completas, se cuentan solo las necesarias durante el circuito y no se cuenta cargar después de regresar al hub.

El grafo de visibilidad incluye puntos de servicio y vértices auxiliares desplazados hacia fuera de los obstáculos. Tocar el borde de una zona no-fly también se considera prohibido. Se construyen cuatro matrices dirigidas mediante Dijkstra con costes distancia + peso * riesgo, para pesos 0, 0.5, 2 y 8. La energía aumenta un 25 % como máximo al viajar hacia el este. Los algoritmos eligen un perfil por circuito. Esta discretización limita el conjunto de caminos considerado.

Los destinos se visitan una vez como servicio. Los puntos auxiliares solo describen la trayectoria. Pasar por un punto de servicio durante un tramo no añade otra entrega. Las zonas sensibles penalizan la exposición y permiten el paso. Las zonas no-fly impiden el paso.

## Alcance de las soluciones

Se conserva un archivo de Pareto de tres objetivos. La búsqueda BB es exacta si acaba de explorar los cuatro perfiles y marca certificado=true. El presupuesto por defecto es de 2 000 000 de nodos por perfil para N menor o igual a 10, y de 3 000 para N mayor. La instancia N=10 completa la búsqueda de los cuatro perfiles. Las de 15, 20 y 25 agotan el presupuesto y sus resultados son aproximaciones. El parámetro --presupuesto-pequeno controla el primer límite y --presupuesto el segundo. El caso de comprobación de cinco destinos sí termina y coincide con enumerar todas las permutaciones.

Geo y SA tampoco certifican optimalidad. BB y SA incluyen la misma construcción inicial de Geo. El coste de esa construcción entra en sus mediciones. En cada perfil del recocido se sortea una ponderación de recargas entre 0, 0.4 y 0.8, y se prueban 2500 pasos. La semilla permite repetir esos sorteos.

El tiempo medio usa cinco ejecuciones completas, incluido el preprocesado del grafo. La memoria se mide en una ejecución adicional con la primera semilla mediante tracemalloc, fuera del cronometraje. Es el pico de asignaciones Python rastreadas. La normalización de las métricas se calcula con el conjunto de resultados de cada mapa y es común a todos sus métodos y réplicas. El hipervolumen usa referencia (1.1,1.1,1.1), con máximo 1.331. La diversidad es la distancia euclídea media entre todas las parejas de puntos del frente normalizado.
