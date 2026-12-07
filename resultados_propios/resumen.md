# Resumen de resultados (versión entrega2-1.0)

| Caso | n | aristas | r | B | Método P1 | Duración | Ahorro | Costo | ms P1 | Cobertura P2 | ms P2 | V1 costo voraz → exacto | V2 duración voraz → exacto | V3 duración heurística → exacto | Verif. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| caso_01_propio_01_ejemplo_informe_n4 | 4 | 3 | 4 | 7 | programacion_dinamica_cadena | 36 → 26 | 10 | 7 | 0.0073 | 2 | 0.0042 | 12 → 12 | 17 → 17 | 26 → 26 | OK |
| caso_02_propio_02_voraz_no_optimo | 3 | 2 | 6 | 6 | programacion_dinamica_cadena | 18 → 13 | 5 | 6 | 0.0058 | 3 | 0.0047 | 18 → 13 | 11 → 11 | 13 → 13 | OK |
| caso_03_propio_03_diamante | 4 | 4 | 4 | 5 | ramificacion_y_acotamiento | 14 → 8 | 6 | 5 | 0.0134 | 2 | 0.0037 | 14 → 14 | 6 → 6 | 8 → 8 | OK |
| caso_04_propio_04_rutas_paralelas_20 | 20 | 26 | 12 | 72 | ramificacion_y_acotamiento | 144 → 102 | 42 | 71 | 2.7018 | 5 | 0.0252 | 27 → 22 | 102 → 102 | 103 → 102 | OK |
| caso_05_propio_05_rutas_paralelas_30 | 30 | 42 | 15 | 100 | ramificacion_y_acotamiento | 264 → 197 | 67 | 97 | 10.409 | 7 | 0.05 | 36 → 36 | 200 → 200 | 199 → no ejecutado | OK |
| caso_06_propio_06_cadena_200 | 200 | 199 | 30 | 1500 | programacion_dinamica_cadena | 4594 → 3270 | 1324 | 1500 | 25.3624 | 7 | 0.4183 | 38 → 35 | 3272 → 3272 | 3270 → 3270 | OK |
| caso_07_propio_07_cadena_500 | 500 | 499 | 60 | 5000 | programacion_dinamica_cadena | 10861 → 7167 | 3694 | 5000 | 193.7152 | 12 | 1.3933 | 61 → 61 (no probado) | 7173 → no se hizo | 7167 → 7167 | OK |
| caso_08_propio_08_infactible | 3 | 2 | 4 | 4 | programacion_dinamica_cadena | 18 → 15 | 3 | 4 | 0.007 | infactible | — | infactible | infactible | 15 → 15 | OK |
| caso_09_propio_09_presupuesto_cero | 3 | 2 | 3 | 0 | programacion_dinamica_cadena | 18 → 18 | 0 | 0 | 0.0066 | 3 | 0.0049 | 18 → 18 | 12 → 12 | 18 → 18 | OK |
| caso_10_propio_10_paralelo_40_ancho8 | 40 | 128 | 20 | 150 | ramificacion_y_acotamiento | 151 → 120 | 31 | 150 | 1284.698 | 7 | 0.0493 | 39 → 39 | 120 → 120 | 125 → no ejecutado | OK |
| caso_11_propio_11_reduccion_grafo_5_vertices | 5 | 4 | 6 | 5 | programacion_dinamica_cadena | 22 → 16 | 6 | 5 | 0.0093 | 3 | 0.0071 | 16 → 16 | 13 → 13 | 16 → 16 | OK |
| caso_12_propio_12_heuristica_ramas_gemelas | 3 | 2 | 3 | 7 | ramificacion_y_acotamiento | 20 → 16 | 4 | 6 | 0.0474 | 2 | 0.0046 | 11 → 11 | 11 → 11 | 20 → 16 | OK |
| caso_13_propio_13_auditoria_con_costos | 6 | 5 | 4 | 12 | programacion_dinamica_cadena | 65 → 52 | 13 | 12 | 0.0129 | 1 | 0.0052 | 50 → 25 | no alcanza → 45 | 52 → 52 | OK |
| caso_14_propio_14_heuristica_cadena | 3 | 2 | 2 | 5 | programacion_dinamica_cadena | 24 → 14 | 10 | 5 | 0.005 | 1 | 0.0032 | 7 → 7 | 9 → 9 | 19 → 14 | OK |
