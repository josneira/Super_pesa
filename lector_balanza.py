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
