from etl.camara.coleta import _em_paralelo


def test_falha_de_um_deputado_nao_derruba_os_outros():
    feitos = []

    def fn(dep):
        if dep == 2:
            raise RuntimeError("HTTP 504")
        feitos.append(dep)

    pendentes = _em_paralelo("x", fn, [1, 2, 3], log=lambda m: None, workers=1, desistir_apos=5)
    assert pendentes == [2]
    assert sorted(feitos) == [1, 3]


def test_endpoint_fora_do_ar_para_depois_de_falhas_seguidas():
    chamados = []

    def fn(dep):
        chamados.append(dep)
        raise RuntimeError("HTTP 504")

    ids = list(range(10))
    pendentes = _em_paralelo("x", fn, ids, log=lambda m: None, workers=1, desistir_apos=3)
    assert pendentes == ids  # todos ficam pendentes para a próxima coleta
    assert chamados == [0, 1, 2]  # mas só os 3 primeiros chegaram a ir para a rede
