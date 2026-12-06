# ADA 2026-B · Grupo 3 (Ruta) · Segunda entrega

Los dos problemas del proyecto y sus tres variantes, en Python, sin librerías externas.

- **Parte 1, aceleración.** Dado un flujo de etapas (duración `t_i`, costo de acelerar `c_i`, reducción `d_i`) y un presupuesto `B`, escoge las etapas a acelerar para minimizar la duración total.
  Si el flujo es una cadena usa programación dinámica (mochila 0/1, tiempo O(n·B)); si tiene rutas paralelas usa ramificación y acotamiento (exacto, exponencial en el peor caso).
- **Parte 2, auditoría.** Escoge el menor número de etapas que cubra todas las categorías de riesgo, con el voraz de mayor ganancia (O(n·r·min(n,r)), factor H(d) del óptimo).
- **Variante 1, auditoría con costos.** Cada auditoría cuesta `a_j` y se minimiza el costo total. Voraz de menor costo por categoría nueva (mismo O(n·r·min(n,r)) y misma garantía H(d)) más una cobertura exacta por ramificación y acotamiento para compararlo.
- **Variante 2, presupuesto conjunto.** Un solo presupuesto paga la auditoría y la aceleración.
- **Variante 3, rutas paralelas.** La aceleración en un flujo con ramas paralelas, donde la duración es la de la ruta más larga.

La versión está en `src/ada/__init__.py` (`VERSION`) y sale en cada archivo de resultados. Informe, manual, código y resultados corresponden a la misma versión.

## Cómo correrlo

Requiere **Python 3.10 o más nuevo** (probado con 3.13). Desde la carpeta del repositorio:

```bash
python ejecutar_casos.py                       # casos de la profesora (casos/)  ->  resultados/
python ejecutar_casos.py casos_propios --salida resultados_propios
python ejecutar_casos.py casos_monitor --salida resultados_monitor
python -m pytest -q                            # pruebas (necesita: pip install -r requirements.txt)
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

## Validación experimental

```bash
python experimentos.py --rapido                # comprueba en segundos que todo corre
python experimentos.py                         # tamaños completos  ->  resultados_experimentos/
python experimentos.py --lista                 # qué experimentos hay
python experimentos.py --solo e3 e4            # solo algunos
```

Cada experimento deja sus datos (`.csv`), sus ajustes (`.json`: pendiente y R² en escala log-log) y sus gráficas (`.pdf` para el informe y `.png`). Las gráficas necesitan `matplotlib`; sin él se escriben igual los datos y los ajustes. Las instancias se generan con semilla fija (`src/ada/sinteticas.py`), así que se pueden repetir exactas.

## Contenido

| Carpeta o archivo | Qué es |
|---|---|
| `ejecutar_casos.py` | programa principal |
| `experimentos.py` | validación experimental: mide, ajusta y grafica |
| `src/ada/` | lector de casos, algoritmos de las partes y las variantes, verificadores, medición, generadores y experimentos (`exp_*.py`) |
| `tests/` | pruebas automáticas (fuerza bruta, casos borde, errores de entrada) |
| `casos/` | casos de la profesora, sin modificar |
| `casos_propios/`, `generar_casos.py` | casos propios (rutas paralelas, cadenas grandes, infactible, voraz no óptimo, auditoría con costos…) y su generador |
| `casos_monitor/` | casos del monitor, uno por variante |
| `resultados/`, `resultados_propios/` | salida, tiempo y traza por caso |
| `resultados_experimentos/` | datos, ajustes y gráficas de `experimentos.py` |
| `docs/` | `Informe_Tecnico.pdf`, `Manual_Tecnico.pdf` y sus fuentes `.tex` |

Más detalle de formatos, algoritmos y limitaciones en `docs/Manual_Tecnico.pdf`.

## Candidatos a auditar y costos

Confirmado por la profesora: cada etapa es un candidato a auditar y cubre su propia lista `riesgos_cubiertos_auditoria_completa` (se usa la auditoría completa). De `variaciones_auditoria` solo se lee el `costo` de la variación `"completa"`: es el costo de auditoría `a_j` que usan las variantes 1 y 2. Si la etapa no la trae, se usa el campo `costo_auditoria`. Las demás variaciones (auditorías parciales) no se usan.
