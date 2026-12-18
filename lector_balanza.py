"""
lector_balanza.py - Lee los archivos de pesos individuales que exporta la balanza.

Formato esperado (texto con tabulaciones, normalmente UTF-16):
  Archivo:<TAB>P1 C31<TAB><TAB>Recuento:<TAB>78 ...      <- encabezado de un corral (nombre en la 2.ª columna)
  Archivo<TAB>Número<TAB>Fecha y hora<TAB>Peso [kg]<TAB>...   <- títulos de las columnas
  P1 C31<TAB>1<TAB>2025-01-01 07:52:25<TAB>2.512<TAB>...      <- una fila por pollo (el peso está en la 4.ª columna)
Un mismo archivo puede traer varios corrales, uno después de otro.
Solo usa la librería estándar de Python.
"""


def _num(txt):
    """Convierte '2.512' o '2,512' a número. Devuelve None si está vacío o no es número."""
    txt = (txt or "").strip().replace(",", ".")
    if not txt:
        return None
    try:
        return float(txt)
    except ValueError:
        return None


def _decodificar(crudo):
    """Convierte los bytes del archivo en texto (UTF-16 si trae marca o muchos ceros; si no, UTF-8 o latin-1)."""
    if crudo[:2] in (b"\xff\xfe", b"\xfe\xff") or crudo[:200].count(b"\x00") > 20:
        try:
            return crudo.decode("utf-16")
        except UnicodeDecodeError:
            pass
    try:
        return crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        return crudo.decode("latin-1")


def leer_planilla(crudo):
    """Lee una planilla simple (CSV) con pesos anotados a mano. Acepta dos formas:
      - LARGA: una columna con el nombre del corral y otra con el peso (títulos que contengan 'corral' y 'peso' o 'kg').
      - ANCHA: una columna por corral (el título es el nombre del corral) y debajo sus pesos.
    Separador: coma, punto y coma o tabulación. Decimal: punto o coma (2.35 o 2,35).
    Devuelve la misma lista de corrales que leer_balanza."""
    lineas = [l for l in _decodificar(crudo).splitlines() if l.strip()]
    if not lineas:
        return []
    primera = lineas[0]
    sep = "\t" if "\t" in primera else (";" if ";" in primera else ("," if "," in primera else None))
    # sep=None: una sola columna (así la coma decimal de "2,5" no se confunde con un separador)
    filas = [[c.strip() for c in (l.split(sep) if sep else [l])] for l in lineas]
    titulos = filas[0]
    datos = filas[1:]
    bajo = [t.lower() for t in titulos]
    col_corral = next((i for i, t in enumerate(bajo) if "corral" in t), None)
    col_peso = next((i for i, t in enumerate(bajo) if "peso" in t or "kg" in t), None)
    corrales = {}
    if col_peso is not None:                                   # forma larga (o un solo corral sin columna de nombre)
        for f in datos:
            if col_peso >= len(f):
                continue
            nombre = f[col_corral] if col_corral is not None and col_corral < len(f) and f[col_corral] else "Corral 1"
            c = corrales.setdefault(nombre, {"corral": nombre, "pesos": [], "filas_raras": 0})
            p = _num(f[col_peso])
            if p is None:
                c["filas_raras"] += 1
            else:
                c["pesos"].append(p)
    else:                                                      # forma ancha: una columna por corral
        for j, nombre in enumerate(titulos):
            if not nombre:
                continue
            c = {"corral": nombre, "pesos": [], "filas_raras": 0}
            for f in datos:
                if j < len(f) and f[j]:
                    p = _num(f[j])
                    if p is None:
                        c["filas_raras"] += 1
                    else:
                        c["pesos"].append(p)
            corrales[nombre] = c
    return list(corrales.values())


def leer_balanza(crudo):
    """Recibe los bytes de un archivo de la balanza y devuelve una lista de corrales:
    [{"corral": "P1 C31", "pesos": [2.512, ...], "filas_raras": n}, ...]"""
    corrales, actual = [], None
    for linea in _decodificar(crudo).splitlines():
        cols = linea.split("\t")
        if cols[0].strip() == "Archivo:":
            nombre = cols[1].strip() if len(cols) > 1 else ""
            actual = {"corral": nombre or "sin nombre", "pesos": [], "filas_raras": 0}
            corrales.append(actual)
            continue
        if actual is None or len(cols) < 4 or cols[0].strip() in ("", "Archivo"):
            continue
        if _num(cols[1]) is None:      # no es fila de pollo (ej. líneas "Balanza:" o "Nota:" del encabezado)
            continue
        peso = _num(cols[3])
        if peso is None:
            actual["filas_raras"] += 1
        else:
            actual["pesos"].append(peso)
    return corrales
