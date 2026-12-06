"""Leer un caso grande cuesta O(n + m): los ids se buscan en un conjunto, no en una lista."""

import time

import pytest

from ada import sinteticas
from ada.entrada import leer_instancia
from ada.errores import ErrorDeEntrada


def test_leer_un_caso_de_20000_etapas_es_rapido():
    caso = sinteticas.capas(20000, 8, 1)  # unas 90 000 aristas; con la búsqueda en lista tardaba ~15 s
    inicio = time.perf_counter()
    inst = leer_instancia(caso)
    assert inst.n == 20000 and time.perf_counter() - inicio < 5


def test_un_id_que_no_es_texto_sigue_dando_error_claro():
    caso = sinteticas.capas(5, 2, 1)
    caso["flujo"][0]["origen"] = ["E01"]
    with pytest.raises(ErrorDeEntrada, match="no es una etapa conocida"):
        leer_instancia(caso)
