# ADA 2026-B · Grupo 3 (Ruta) · Segunda entrega
 
Los dos problemas del proyecto y sus tres variantes, en Python, sin librerías externas.
 
- **Parte 1, aceleración.** Dado un flujo de etapas (duración `t_i`, costo de acelerar `c_i`, reducción `d_i`) y un presupuesto `B`, escoge las etapas a acelerar para minimizar la duración total.
  Si el flujo es una cadena usa programación dinámica (mochila 0/1, tiempo O(n·B)); si tiene rutas paralelas usa ramificación y acotamiento (exacto, exponencial en el peor caso).
- **Parte 2, auditoría.** Escoge el menor número de etapas que cubra todas las categorías de riesgo, con el voraz de mayor ganancia (O(n·r·min(n,r)), factor H(d) del óptimo).
- **Variante 1, auditoría con costos.** Cada auditoría cuesta `a_j` y se minimiza el costo total. Voraz de menor costo por categoría nueva (mismo O(n·r·min(n,r)) y misma garantía H(d)) más una cobertura exacta por ramificación y acotamiento para compararlo.
- **Variante 2, presupuesto conjunto.** Un solo presupuesto paga la auditoría y la aceleración.
- **Variante 3, rutas paralelas.** La aceleración en un flujo con ramas paralelas, donde la duración es la de la ruta más larga.
 
La versión está en `src/ada/__init__.py` (`VERSION`) y sale en cada archivo de resultados. Informe, manual, código y resultados de los casos corresponden a la misma versión. Los experimentos se corrieron con el código de esta entrega antes de cambiar el número, así que su `.json` todavía dice `entrega1-1.1`.
 
## Cómo correrlo
 
Requiere **Python 3.10 o más nuevo** (probado con 3.12 y 3.13). Desde la carpeta del repositorio:
 
```bash
python ejecutar_casos.py                       # casos de la profesora (casos/)  ->  resultados/
python ejecutar_casos.py casos_propios --salida resultados_propios
python ejecutar_casos.py casos_monitor --salida resultados_monitor
python -m pytest -q                            # pruebas (necesita: pip install -r requirements.txt)
```
 
Para regenerar de una vez todo lo que cita el informe (los cinco grupos de casos de abajo, con 15 repeticiones, y las tablas del informe):

```bash
python regenerar_resultados.py                 # tarda unos minutos; --mostrar lista los pasos sin correrlos
```

Para probar otros casos basta dejar los `.json` en `casos/` (mismo formato) y volver a correr el primer comando; no hay que editar el código.
 
Por cada caso se crea `resultados/caso_XX_<nombre>/` con:
 
- la salida de cada parte (`parte1_salida.json`, `parte2_salida.json`, `variante1_salida.json`, `variante2_salida.json`, `variante3_salida.json`);
- su traza (los mismos nombres con `_traza`, más `traza_legible.txt`, que lo cuenta en texto);
- el tiempo (`tiempos.json`) y la verificación independiente (`verificacion.json`).
 
`resultados/resumen.md` resume todos los casos. Si un caso no trae los datos de una variante (por ejemplo, sin costos de auditoría), esa variante dice `"aplica": false` y por qué, sin error.
 
Resultado esperado para `casos/entrada_G3_mochila_20_nodos.json`:
 
| | |
|---|---|
| Parte 1 | acelera E02, E03, E04, E06, E08, E12 · costo 72 de 72 · duración 501 → 446 (ahorro 55) |
| Parte 2 | cobertura de 4: E01, E16, E06, E03 (óptima) |
| Variante 1 | voraz: E01, E16, E06, E13 (costo 27) · óptimo: E11, E12, E13, E14 (costo 26) |
| Variante 2 | duración 446 con el voraz · 445 con el exacto |
| Variante 3 | duración 446 con la heurística y con el exacto |
 
Los tiempos cambian de una máquina a otra; lo demás es determinista.
 
## Casos de control de la guía
 
Los casos de control de `Segunda_Entrega_2026B.pdf` están en `casos_control/`. Cada uno se reproduce con un comando:
 
```bash
python ejecutar_casos.py casos_control/control_variante_3_guia.json --salida resultados_control_v3   # Tabla 4.1
python ejecutar_casos.py casos_control/control_variante_4_guia.json --salida resultados_control_v4   # Tablas 4.2 y 4.3
python ejecutar_casos.py casos/entrada_G3_mochila_20_nodos.json                                    # caso de la profesora
python ejecutar_casos.py casos_monitor --salida resultados_monitor                                 # casos del monitor
python -m pytest -q tests/test_casos_control.py                                                     # los exige exactos
```
 
| Control | Resultado esperado (el de la guía) |
|---|---|
| Variante 3, Tabla 4.1 (A→B, A→C, B→C, C→D; B = 4) | sin acelerar 39 · heurística {B}, costo 1, duración 35 · enumeración {C}, costo 4, duración 28 |
| Variante 4, Tablas 4.2 y 4.3 (con cruces; B = 7) | heurística {B, F}, duración 22, ruta final A→C→E→F · óptimo {A, E, F}, costo 7, duración 15, ruta A→B→E→F |
 
La variante 4 es para equipos de tres; se deja como prueba extra del exacto general. La heurística desempata como pide la guía: mayor `d_i/c_i`; si empatan, mayor `d_i` y luego menor índice; si hay varias rutas críticas, la lexicográficamente menor. En una cadena, el subconjunto del exacto coincide con el de la mochila de la primera entrega.
 
## Validación experimental
 
```bash
python experimentos.py --rapido                # comprueba en segundos que todo corre
python experimentos.py                         # tamaños completos  ->  resultados_experimentos/
python experimentos.py --lista                 # qué experimentos hay
python experimentos.py --solo e3 e4            # solo algunos
```
 
Los experimentos e0, e3 y e4 se corrieron en una máquina y e1, e2 y e5 a e9 en otra (cada `.json` dice cuál); e9 con `--repeticiones 15`. Después de correr casos o experimentos, `python docs/generar_tablas.py` y `python docs/generar_tablas_variantes.py` pasan las cifras al informe (`regenerar_resultados.py` ya los corre al final).

Cada experimento deja sus datos (`.csv`), sus ajustes (`.json`: pendiente y R² en escala log-log) y sus gráficas (`.pdf` para el informe y `.png`). Las gráficas necesitan `matplotlib`; sin él se escriben igual los datos y los ajustes. Las instancias se generan con semilla fija (`src/ada/sinteticas.py`), así que se pueden repetir exactas.
 
## Contenido
 
| Carpeta o archivo | Qué es |
|---|---|
| `ejecutar_casos.py` | programa principal |
| `regenerar_resultados.py` | corre todos los casos (profesora, propios, monitor y controles) y escribe las tablas del informe |
| `experimentos.py` | validación experimental: mide, ajusta y grafica |
| `src/ada/` | lector de casos, algoritmos de las partes y las variantes, verificadores, medición, generadores y experimentos (`exp_*.py`) |
| `tests/` | pruebas automáticas (fuerza bruta, casos borde, errores de entrada) |
| `casos/` | casos de la profesora, sin modificar |
| `casos_propios/`, `generar_casos.py` | casos propios (rutas paralelas, cadenas grandes, infactible, voraz no óptimo, auditoría con costos…) y su generador |
| `casos_monitor/` | casos del monitor, uno por variante |
| `casos_control/` | casos de control de la guía (variantes 3 y 4) |
| `resultados/`, `resultados_propios/`, `resultados_monitor/` | salida, tiempo y traza por caso |
| `resultados_control_v3/`, `resultados_control_v4/` | resultados de los casos de control de la guía |
| `resultados_experimentos/` | datos, ajustes y gráficas de `experimentos.py` |
| `docs/` | `Informe_Tecnico.pdf`, `Manual_Tecnico.pdf`, sus fuentes `.tex` y los generadores de sus tablas (`generar_tablas.py`, `generar_tablas_variantes.py`) |
 
Más detalle de formatos, algoritmos y limitaciones en `docs/Manual_Tecnico.pdf`.
 
## Candidatos a auditar y costos
 
Confirmado por la profesora: cada etapa es un candidato a auditar y cubre su propia lista `riesgos_cubiertos_auditoria_completa` (se usa la auditoría completa). De `variaciones_auditoria` solo se lee el `costo` de la variación `"completa"`: es el costo de auditoría `a_j` que usan las variantes 1 y 2. Si la etapa no la trae, se usa el campo `costo_auditoria`. Las demás variaciones (auditorías parciales) no se usan.
 