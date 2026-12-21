"""
logica_cv.py - Cálculos de la pestaña "n según CV" (sin Streamlit, para poder probarlos solos).
Usa las funciones de recomendar_n.py sin reescribirlas.
"""
import statistics

import recomendar_n as rn


def leer_pesos(texto):
    """Convierte un texto con pesos en una lista de números.
    Acepta coma decimal (2,35). Los pesos van separados por espacio, ';' o salto de línea (no por coma).
    Devuelve (lista_de_pesos, lista_de_textos_que_no_se_entendieron)."""
    pesos, malos = [], []
    for trozo in texto.replace(";", " ").split():
        try:
            pesos.append(float(trozo.replace(",", ".")))
        except ValueError:
            malos.append(trozo)
    return pesos, malos


def n_para_cv(cv, n_corral, tolerancia, confianza, margen, n_primera):
    """n total recomendado (con margen) para un CV medido (en fracción)."""
    return rn.recomendar_n_dos_pasos(cv, n_corral, tolerancia, confianza, margen, n_primera)


def n_sin_margen(cv, n_corral, tolerancia, confianza, n_primera):
    """Lo mismo pero sin el seguro del margen (solo para comparar)."""
    return rn.recomendar_n_dos_pasos(cv, n_corral, tolerancia, confianza, 0.0, n_primera)


def tabla_cv(n_corral, tolerancia, confianza, margen, n_primera, cv_desde=0.06, cv_hasta=0.16, paso=0.005):
    """Lista de filas {cv, n_total, faltan, porcentaje} para CV de cv_desde a cv_hasta (de a 'paso')."""
    filas = []
    k = 0
    while True:
        cv = round(cv_desde + k * paso, 6)
        if cv > cv_hasta + 1e-9:
            break
        n = n_para_cv(cv, n_corral, tolerancia, confianza, margen, n_primera)
        filas.append({"cv": cv, "n_total": n, "faltan": max(0, n - n_primera),
                      "porcentaje": 100.0 * n / n_corral})
        k += 1
    return filas


def error_relativo(cv, n_muestra, n_corral, confianza):
    """Error esperado (en fracción, ±) del promedio con una muestra de n_muestra pollos de un corral de n_corral,
    con la confianza dada: z · CV · raíz(1/n − 1/N)  (con corrección por corral finito)."""
    if n_muestra <= 0 or n_muestra >= n_corral:
        return 0.0
    z = rn.NormalDist().inv_cdf((1 + confianza) / 2)
    return z * cv * (1.0 / n_muestra - 1.0 / n_corral) ** 0.5


def peso_corral(promedio, n_corral, error):
    """Peso total estimado del corral (kg) = promedio por pollo × pollos del corral, con su rango ± error (fracción).
    Devuelve (total, mínimo, máximo)."""
    total = promedio * n_corral
    return total, total * (1 - error), total * (1 + error)


def miles(x, decimales=0):
    """Formatea un número con punto de miles y coma decimal (ej. 1.234,5)."""
    s = "{:,.{d}f}".format(x, d=decimales)
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def resumen_corrales(corrales, n_corral, tolerancia, confianza, margen, n_primera):
    """Para cada corral leído de la balanza: pollos pesados, promedio, CV y n total recomendado.
    Los corrales con menos de 2 pesos se dejan fuera (no se puede calcular el CV)."""
    filas = []
    for c in corrales:
        pesos = c["pesos"]
        if len(pesos) < 2:
            continue
        cv = rn.cv_de_muestra(pesos)
        n = n_para_cv(cv, n_corral, tolerancia, confianza, margen, n_primera)
        filas.append({"corral": c["corral"], "pollos": len(pesos), "promedio": statistics.mean(pesos),
                      "cv": cv, "n_total": n, "faltan": max(0, n - len(pesos))})
    return filas
