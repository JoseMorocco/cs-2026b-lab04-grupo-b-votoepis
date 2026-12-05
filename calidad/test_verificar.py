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
