# Resumen de resultados (versión entrega2-1.0)

| Caso | n | aristas | r | B | Método P1 | Duración | Ahorro | Costo | ms P1 | Cobertura P2 | ms P2 | V1 costo voraz → exacto | V2 duración voraz → exacto | V3 duración heurística → exacto | Verif. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| caso_01_propio_01_ejemplo_informe_n4 | 4 | 3 | 4 | 7 | programacion_dinamica_cadena | 36 → 26 | 10 | 7 | 0.007 | 2 | 0.0045 | 12 → 12 | 17 → 17 | 26 → 26 | OK |
| caso_02_propio_02_voraz_no_optimo | 3 | 2 | 6 | 6 | programacion_dinamica_cadena | 18 → 13 | 5 | 6 | 0.0057 | 3 | 0.0049 | 18 → 13 | 11 → 11 | 13 → 13 | OK |
| caso_03_propio_03_diamante | 4 | 4 | 4 | 5 | ramificacion_y_acotamiento | 14 → 8 | 6 | 5 | 0.0128 | 2 | 0.0041 | 14 → 14 | 6 → 6 | 8 → 8 | OK |
| caso_04_propio_04_rutas_paralelas_20 | 20 | 26 | 12 | 72 | ramificacion_y_acotamiento | 144 → 102 | 42 | 71 | 3.0614 | 5 | 0.022 | 27 → 22 | 102 → 102 | 103 → 102 | OK |
| caso_05_propio_05_rutas_paralelas_30 | 30 | 42 | 15 | 100 | ramificacion_y_acotamiento | 264 → 197 | 67 | 97 | 6.1614 | 7 | 0.0318 | 36 → 36 | 200 → 200 | 199 → no ejecutado | OK |
| caso_06_propio_06_cadena_200 | 200 | 199 | 30 | 1500 | programacion_dinamica_cadena | 4594 → 3270 | 1324 | 1500 | 28.2593 | 7 | 0.4331 | 38 → 35 | 3272 → 3272 | 3270 → 3270 | OK |
| caso_07_propio_07_cadena_500 | 500 | 499 | 60 | 5000 | programacion_dinamica_cadena | 10861 → 7167 | 3694 | 5000 | 189.9423 | 12 | 1.2615 | 61 → 61 (no probado) | 7173 → no se hizo | 7167 → 7167 | OK |
| caso_08_propio_08_infactible | 3 | 2 | 4 | 4 | programacion_dinamica_cadena | 18 → 15 | 3 | 4 | 0.005 | infactible | — | infactible | infactible | 15 → 15 | OK |
| caso_09_propio_09_presupuesto_cero | 3 | 2 | 3 | 0 | programacion_dinamica_cadena | 18 → 18 | 0 | 0 | 0.0046 | 3 | 0.0035 | 18 → 18 | 12 → 12 | 18 → 18 | OK |
| caso_10_propio_10_paralelo_40_ancho8 | 40 | 128 | 20 | 150 | ramificacion_y_acotamiento | 151 → 120 | 31 | 150 | 1151.3264 | 7 | 0.049 | 39 → 39 | 120 → 120 | 125 → no ejecutado | OK |
| caso_11_propio_11_reduccion_grafo_5_vertices | 5 | 4 | 6 | 5 | programacion_dinamica_cadena | 22 → 16 | 6 | 5 | 0.0145 | 3 | 0.0074 | 16 → 16 | 13 → 13 | 16 → 16 | OK |
| caso_12_propio_12_heuristica_ramas_gemelas | 3 | 2 | 3 | 7 | ramificacion_y_acotamiento | 20 → 16 | 4 | 6 | 0.0596 | 2 | 0.0047 | 11 → 11 | 11 → 11 | 20 → 16 | OK |
| caso_13_propio_13_auditoria_con_costos | 6 | 5 | 4 | 12 | programacion_dinamica_cadena | 65 → 52 | 13 | 12 | 0.01 | 1 | 0.0044 | 50 → 25 | no alcanza → 45 | 52 → 52 | OK |
| caso_14_propio_14_heuristica_cadena | 3 | 2 | 2 | 5 | programacion_dinamica_cadena | 24 → 14 | 10 | 5 | 0.0082 | 1 | 0.0037 | 7 → 7 | 9 → 9 | 19 → 14 | OK |
