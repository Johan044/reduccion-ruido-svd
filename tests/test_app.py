"""Prueba de humo de la interfaz: la app carga y procesa una mezcla sin errores."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_carga_y_procesa():
    at = AppTest.from_file(APP, default_timeout=180).run()
    assert not at.exception
    texto = " ".join(m.value for m in at.markdown)
    assert "mayor mejora de SI-SDR" in texto
    assert "mejora de SI-SDR" in texto  # dial
    assert len(at.dataframe) >= 1
