"""Controles de fallo del verificador, con archivos sintéticos aislados."""


from calidad import verificar


def test_secretos_no_expone_valores(tmp_path, monkeypatch):
    valor = "ejemplo_sintetico_no_utilizable"
    (tmp_path / "demo.py").write_text('password = "' + valor + '"', encoding="utf-8")
    monkeypatch.setattr(verificar, "OBJETIVO", tmp_path)
    monkeypatch.setattr(verificar, "RAIZ", tmp_path)
    resultado = verificar.secretos()
    assert not resultado["aprobada"]
    assert valor not in str(resultado)


def test_dependencia_inventada_se_rechaza():
    errores = []
    verificar.comprobar_externa("paquete_inventado_lab12", {}, {}, errores)
    assert errores == ["Dependencia no aprobada: paquete_inventado_lab12"]


def test_error_de_herramienta_no_se_declara_aprobado():
    def fallar():
        raise OSError("detalle privado")
    resultado = verificar.proteger(fallar)
    assert not resultado["aprobada"]
    assert "detalle privado" not in str(resultado)


def test_radon_no_omite_version_historica(tmp_path, monkeypatch):
    from pathlib import Path
    original = Path(__file__).parent / "fixtures/servicio_original.txt"
    destino = tmp_path / "src/votacion/antes/servicio.py"
    destino.parent.mkdir(parents=True)
    destino.write_bytes(original.read_bytes())
    monkeypatch.setattr(verificar, "RAIZ", tmp_path)
    monkeypatch.setattr(verificar, "OBJETIVO", tmp_path / "src/votacion")
    resultado = verificar.radon()
    assert not resultado["aprobada"]
    assert any(m["archivo"] == "src/votacion/antes/servicio.py" and m["cc"] == 18
               for m in resultado["excesos"])


def test_ramas_octava_compuerta(tmp_path, monkeypatch):
    """Octava compuerta: cobertura de ramas >=80% sobre los tres módulos nuevos.

    Simula ejecutar() escribiendo JSON de coverage:
    8/10 + returncode 0 aprueba; 7/10 falla; 0 ramas falla; 10/10 con exit 1 falla;
    reporte ausente falla. No altera pruebas existentes ni umbrales.
    """
    import json
    from pathlib import Path

    contador = [0]

    def simular(branches, covered, code=0, escribir=True):
        contador[0] += 1
        caso = tmp_path / ("caso-" + str(contador[0]))
        caso.mkdir()
        def fake_ejecutar(argumentos, entorno=None):
            if escribir:
                destino = [a for a in argumentos if a.startswith("--cov-report=json:")][0].split("json:", 1)[1]
                Path(destino).write_text(json.dumps({"totals": {"num_branches": branches, "covered_branches": covered}}), encoding="utf-8")
            return (code, "", "")
        monkeypatch.setattr(verificar, "ejecutar", fake_ejecutar)
        return verificar.ramas(caso)

    r = simular(10, 8, 0)  # 8/10 ramas + returncode 0 -> aprueba
    assert r["aprobada"] and r["porcentaje"] == 80 and r["ramas"] == 10 and r["cubiertas"] == 8
    r = simular(10, 7, 0)  # 7/10 ramas -> falla
    assert not r["aprobada"] and r["porcentaje"] == 70
    r = simular(0, 0, 0)  # 0 ramas -> falla
    assert not r["aprobada"] and r["porcentaje"] is None
    r = simular(10, 10, 1)  # 10/10 con exit 1 -> falla
    assert not r["aprobada"] and r["porcentaje"] == 100
    r = simular(10, 8, 0, escribir=False)  # reporte ausente -> falla
    assert not r["aprobada"] and r["porcentaje"] is None
