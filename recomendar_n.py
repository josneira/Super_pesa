"""
recomendar_n.py - Cuántos pollos pesar en un corral, según el CV medido con una primera muestra.

Método en dos pasos (margen +20 %):
  1) Se pesan N_PRIMERA pollos al azar (30) y con ellos se calcula el CV (desviación estándar / promedio).
  2) Con ese CV y los pollos del corral se calcula cuántos pollos pesar EN TOTAL (los 30 ya cuentan).

Como el CV medido con 30 pollos es ruidoso, se le suma un margen de seguridad (+20 % del CV) antes de calcular n.
Solo usa la librería estándar de Python.
"""
import math
import statistics
from statistics import NormalDist

# --- Valores por defecto (se pueden cambiar al llamar a la función) ---
TOLERANCIA = 0.03     # ±3 %: qué tan cerca del promedio real debe quedar la muestra
CONFIANZA = 0.95      # 95 %
MARGEN_CV = 0.20      # seguro: el CV medido se multiplica por (1 + 0,20) antes de calcular n
N_PRIMERA = 30        # pollos de la primera muestra (cuentan dentro del n total)


def n_formula(cv, n_corral, tolerancia=TOLERANCIA, confianza=CONFIANZA):
    """Fórmula clásica n = (z·CV/tolerancia)², con corrección porque el corral es finito (n_corral pollos). Devuelve un decimal."""
    if cv < 0 or n_corral <= 0:
        raise ValueError("cv debe ser >= 0 y n_corral > 0")
    z = NormalDist().inv_cdf((1 + confianza) / 2)
    n0 = (z * cv / tolerancia) ** 2
    return n0 / (1 + n0 / n_corral)


def recomendar_n_dos_pasos(cv_medido, n_corral, tolerancia=TOLERANCIA, confianza=CONFIANZA,
                           margen=MARGEN_CV, n_primera=N_PRIMERA):
    """n TOTAL de pollos a pesar en un corral de 'n_corral' pollos, dado el CV medido con la primera muestra.
    - cv_medido: en fracción (0.10 = 10 %).
    - Nunca devuelve menos que la primera muestra (esos pollos ya se pesaron) ni más que los pollos del corral.
    Ejemplo: recomendar_n_dos_pasos(0.10, 425) -> 54"""
    n = math.ceil(n_formula(cv_medido * (1 + margen), n_corral, tolerancia, confianza))
    return min(n_corral, max(n_primera, n))


def cv_de_muestra(pesos):
    """CV (desviación estándar / promedio) de una lista de pesos. Se necesitan al menos 2 pesos."""
    if len(pesos) < 2:
        raise ValueError("se necesitan al menos 2 pesos")
    return statistics.stdev(pesos) / statistics.mean(pesos)


def recomendar_desde_pesos(primera_muestra, n_corral, **opciones):
    """Atajo: recibe los pesos de la primera muestra (ej. 30 pollos), calcula el CV y devuelve un resumen con
    el CV medido, el n total y cuántos pollos faltan por pesar."""
    cv = cv_de_muestra(primera_muestra)
    n_total = recomendar_n_dos_pasos(cv, n_corral, **opciones)
    return {"cv_medido": cv, "n_total": n_total, "faltan": max(0, n_total - len(primera_muestra)),
            "porcentaje_del_corral": 100.0 * n_total / n_corral}
