"""Pruebas de regenerar_resultados.py: qué corre y en qué orden (sin correr los casos)."""

import pytest

import regenerar_resultados as rr


def test_corre_todas_las_carpetas_y_despues_las_tablas():
    pasos = rr.pasos(15)
    destinos = [p[p.index("--salida") + 1] for p in pasos if "--salida" in p]
    assert destinos == ["resultados", "resultados_propios", "resultados_monitor",
                        "resultados_control_v3", "resultados_control_v4"]
    assert all(p[p.index("--repeticiones") + 1] == "15" for p in pasos if "--repeticiones" in p)
    assert [p[1] for p in pasos[-2:]] == ["docs/generar_tablas.py", "docs/generar_tablas_variantes.py"]


def test_las_carpetas_de_casos_existen():
    for origen, _ in rr.CARPETAS:
        assert (rr.RAIZ / origen).exists(), origen
    for script in rr.TABLAS:
        assert (rr.RAIZ / script).exists(), script


def test_mostrar_no_corre_nada(capsys):
    assert rr.main(["--mostrar", "--repeticiones", "3"]) == 0
    salida = capsys.readouterr().out
    assert "1. python ejecutar_casos.py casos --salida resultados --repeticiones 3" in salida
    assert "7. python docs/generar_tablas_variantes.py" in salida


def test_repeticiones_invalidas():
    with pytest.raises(SystemExit):
        rr.main(["--repeticiones", "0"])


def test_si_un_paso_falla_se_detiene(monkeypatch, capsys):
    corridos = []

    class Resultado:
        def __init__(self, codigo):
            self.returncode = codigo

    def falso_run(comando, cwd):
        corridos.append(comando)
        return Resultado(1 if len(corridos) == 2 else 0)

    monkeypatch.setattr(rr.subprocess, "run", falso_run)
    assert rr.main(["--repeticiones", "1"]) == 1
    assert len(corridos) == 2
    assert "Falló el paso 2" in capsys.readouterr().err
