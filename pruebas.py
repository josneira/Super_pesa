"""pruebas.py - Pruebas simples. Correr con:  py pruebas.py"""
import os
import lector_balanza as lb
import logica_cv as lc

AQUI = os.path.dirname(os.path.abspath(__file__))

# Cálculos conocidos
assert lc.n_para_cv(0.10, 425, 0.03, 0.95, 0.20, 30) == 54
assert lc.n_sin_margen(0.10, 425, 0.03, 0.95, 30) == 39
assert lc.n_para_cv(0.14, 425, 0.03, 0.95, 0.20, 30) == 94
filas = lc.tabla_cv(425, 0.03, 0.95, 0.20, 30)
ns = [f["n_total"] for f in filas]
assert ns == sorted(ns) and len(filas) == 21

# Lectura de pesos pegados
assert lc.leer_pesos("2,35 2.4;2,5\nabc 2,6") == ([2.35, 2.4, 2.5, 2.6], ["abc"])

# Lectura del archivo de ejemplo (3 corrales de 30 pollos, datos inventados)
with open(os.path.join(AQUI, "ejemplo", "ejemplo_balanza.csv"), "rb") as f:
    corrales = lb.leer_balanza(f.read())
assert [c["corral"] for c in corrales] == ["A1 C1", "A1 C2", "A1 C3"]
assert all(len(c["pesos"]) == 30 and c["filas_raras"] == 0 for c in corrales)
res = lc.resumen_corrales(corrales, 425, 0.03, 0.95, 0.20, 30)
assert len(res) == 3 and res[0]["cv"] < res[2]["cv"] and res[0]["n_total"] <= res[2]["n_total"]
print("Todo OK")
for r in res:
    print(r["corral"], "CV %.1f %%" % (r["cv"] * 100), "-> n", r["n_total"])

# Planillas con pesos anotados a mano (forma larga con ; y coma decimal, y forma ancha)
import statistics
orig = lb.leer_balanza(open(os.path.join(AQUI, "ejemplo", "muestra_30_de_425.csv"), "rb").read())
for nombre in ("planilla_a_mano_larga.csv", "planilla_a_mano_ancha.csv"):
    with open(os.path.join(AQUI, "ejemplo", nombre), "rb") as f:
        pl = lb.leer_planilla(f.read())
    assert [c["corral"] for c in pl] == [c["corral"] for c in orig], nombre
    assert all(len(c["pesos"]) == 30 and c["filas_raras"] == 0 for c in pl), nombre
    assert all(abs(a - b) < 1e-9 for c, o in zip(pl, orig) for a, b in zip(c["pesos"], o["pesos"])), nombre
assert lb.leer_planilla("peso\n2,5\n2.6\nx\n".encode())[0]["pesos"] == [2.5, 2.6]   # un solo corral, con un dato malo
rs = lc.resumen_corrales(lb.leer_planilla(open(os.path.join(AQUI, "ejemplo", "planilla_a_mano_larga.csv"), "rb").read()), 425, 0.03, 0.95, 0.20, 30)
assert lc.n_para_cv(statistics.mean(r["cv"] for r in rs), 425, 0.03, 0.95, 0.20, 30) == 55
print("Planillas a mano OK (n del lote = 55)")

# Peso estimado del corral
assert lc.miles(1234567.8) == "1.234.568" and lc.miles(2.4712, 3) == "2,471"
t, lo, hi = lc.peso_corral(2.5, 800, 0.03)
assert t == 2000 and abs(lo - 1940) < 1e-9 and abs(hi - 2060) < 1e-9
# con n recomendado el error esperado queda cerca de la tolerancia (sin margen); con 30 pollos es mayor
assert abs(lc.error_relativo(0.10, 36, 425, 0.95) - 0.03) < 0.003
assert lc.error_relativo(0.10, 30, 425, 0.95) > lc.error_relativo(0.10, 54, 425, 0.95)
assert lc.error_relativo(0.10, 425, 425, 0.95) == 0.0
print("Peso del corral OK")
