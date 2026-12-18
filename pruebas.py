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
