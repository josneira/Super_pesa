"""
app.py - App de pesaje de pollos. Por ahora tiene una pestaña: "n según CV".
Para correrla:  py -m streamlit run app.py
"""
import statistics

import streamlit as st
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import logica_cv as lc  # noqa: E402
import recomendar_n as rn  # noqa: E402
from lector_balanza import leer_balanza, leer_planilla  # noqa: E402

st.set_page_config(page_title="Pesaje de pollos", layout="wide")
st.title("Cuántos pollos pesar")

# ---------------- Barra lateral: controles ----------------
st.sidebar.header("Controles")
tolerancia = st.sidebar.slider("Tolerancia ±%", 1.0, 10.0, rn.TOLERANCIA * 100, 0.5,
                               help="Qué tan cerca del promedio real debe quedar el promedio de los pollos pesados. 3 % significa que se acepta un error de hasta 3 %.") / 100
confianza = st.sidebar.slider("Confianza %", 80, 99, int(rn.CONFIANZA * 100), 1,
                              help="En cuántas veces de cada 100 el promedio debe quedar dentro de la tolerancia.") / 100
margen = st.sidebar.slider("Margen de seguridad sobre el CV %", 0, 50, int(rn.MARGEN_CV * 100), 5,
                           help="El CV medido con pocos pollos es ruidoso. Se le suma este porcentaje (relativo) como seguro. Ejemplo: CV 10 % con margen 20 % se calcula como 12 %.") / 100
n_primera = st.sidebar.number_input("Pollos de la primera muestra", 10, 200, rn.N_PRIMERA, 5,
                                    help="Cuántos pollos se pesan primero para medir el CV. Cuentan dentro del total.")

tab_cv, = st.tabs(["n según CV"])

with tab_cv:
    st.subheader("n según CV")
    st.write("Entrega el CV del lote (escribiéndolo, pegando pesos o subiendo archivos de la balanza) y la app dice cuántos pollos pesar en total por corral.")

    col_a, col_b = st.columns(2)
    n_corral = col_a.number_input("Pollos por corral", 10, 5000, 425, 5,
                                  help="Cuántos pollos tiene cada corral de la unidad.")

    modo = col_b.radio("¿Cómo entregas el CV?",
                       ["Escribo el CV", "Pego los pesos de la primera muestra",
                        "Subo una planilla con pesos anotados a mano", "Subo archivos de la balanza"],
                       help="CV = desviación estándar / promedio. Mide qué tan parejos son los pesos.")
    cv = None
    if modo == "Escribo el CV":
        cv = col_b.number_input("CV del lote %", 1.0, 40.0, 10.0, 0.5,
                                help="Variación de los pesos del lote, en %. Se puede sacar del día 0 o de un pesaje anterior.") / 100

    elif modo == "Pego los pesos de la primera muestra":
        texto = col_b.text_area("Pesos en kg (uno por línea o separados por espacio)", height=120,
                                help="Pega los pesos de los primeros pollos pesados al azar en el corral. Con 30 pollos basta.")
        pesos, malos = lc.leer_pesos(texto)
        if malos:
            col_b.warning("No entendí: " + ", ".join(malos[:5]))
        if len(pesos) >= 2:
            cv = rn.cv_de_muestra(pesos)
            col_b.info("Pollos leídos: %d. CV medido: %.1f %%." % (len(pesos), cv * 100))
        else:
            col_b.info("Faltan pesos (se necesitan al menos 2).")

    else:
        a_mano = modo == "Subo una planilla con pesos anotados a mano"
        if a_mano:
            archivos = col_b.file_uploader("Planilla CSV con los pesos", type=["csv", "txt"], accept_multiple_files=True,
                                           help="CSV con dos columnas (corral, peso_kg) o con una columna por corral. Separador coma, punto y coma o tabulación; decimal con punto o coma. Desde Excel: Guardar como CSV. No se guarda nada.")
            col_b.caption("Formas aceptadas: **a)** columnas `corral` y `peso_kg` (una fila por pollo) · **b)** una columna por corral, con el nombre del corral arriba y los pesos debajo.")
        else:
            archivos = col_b.file_uploader("Archivos CSV de pesos individuales", type=["csv", "txt"], accept_multiple_files=True,
                                           help="Los mismos archivos que exporta la balanza. Cada archivo puede traer uno o varios corrales. Los archivos se leen en tu sesión y no se guardan.")
        corrales = []
        for a in archivos or []:
            corrales += leer_planilla(a.getvalue()) if a_mano else leer_balanza(a.getvalue())
        filas_c = lc.resumen_corrales(corrales, n_corral, tolerancia, confianza, margen, n_primera)
        if archivos and not filas_c:
            col_b.warning("No encontré corrales con pesos en esos archivos. Revisa que tengan el formato indicado.")
        if filas_c:
            st.write("**Corrales leídos** (cada uno tomado como su primera muestra)")
            st.table([{"Corral": f["corral"], "Pollos pesados": f["pollos"], "Promedio (kg)": "%.3f" % f["promedio"],
                       "CV": "%.1f %%" % (f["cv"] * 100), "n total": f["n_total"], "Faltan": f["faltan"]} for f in filas_c])
            if any(f["pollos"] < n_primera for f in filas_c):
                st.warning("Hay corrales con menos de %d pollos pesados: su CV es poco confiable." % n_primera)
            regla = col_b.radio("CV del lote", ["Promedio de los corrales", "El corral más variable"],
                                help="Cuál CV usar para el n del lote. El más variable es más seguro; el promedio es más ajustado.")
            cvs = [f["cv"] for f in filas_c]
            cv = statistics.mean(cvs) if regla == "Promedio de los corrales" else max(cvs)
            col_b.info("CV del lote usado: %.1f %%." % (cv * 100))

    if cv is not None:
        n_total = lc.n_para_cv(cv, n_corral, tolerancia, confianza, margen, n_primera)
        n_sin = lc.n_sin_margen(cv, n_corral, tolerancia, confianza, n_primera)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("n total a pesar", n_total, help="Pollos a pesar por corral, contando los de la primera muestra.")
        c2.metric("Faltan por pesar", max(0, n_total - n_primera), help="n total menos los de la primera muestra.")
        c3.metric("% del corral", "%.1f %%" % (100.0 * n_total / n_corral))
        c4.metric("Sin margen sería", n_sin, help="Lo que daría sin el seguro. Se muestra solo para comparar.")
        if n_total >= n_corral:
            st.warning("Con este CV habría que pesar todo el corral.")

        filas = lc.tabla_cv(n_corral, tolerancia, confianza, margen, n_primera)

        izq, der = st.columns([1, 1])
        with izq:
            st.write("**Tabla: CV medido → n total** (corral de %d pollos)" % n_corral)
            st.table([{"CV medido": "%.1f %%" % (f["cv"] * 100), "n total": f["n_total"],
                       "Faltan": f["faltan"], "% del corral": "%.1f %%" % f["porcentaje"]} for f in filas])
            csv = "cv_medido_pct,n_total,faltan,porcentaje_del_corral\n" + "\n".join(
                "%.1f,%d,%d,%.1f" % (f["cv"] * 100, f["n_total"], f["faltan"], f["porcentaje"]) for f in filas)
            st.download_button("Descargar tabla (CSV)", csv, "n_segun_cv.csv", "text/csv")
        with der:
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.plot([f["cv"] * 100 for f in filas], [f["n_total"] for f in filas], color="#1f77b4", label="n con margen")
            ax.scatter([cv * 100], [n_total], color="#d62728", zorder=3, label="Tu lote: n = %d" % n_total)
            ax.axhline(n_primera, color="gray", linestyle=":", label="Primera muestra (%d)" % n_primera)
            ax.set_xlabel("CV medido (%)")
            ax.set_ylabel("n total de pollos a pesar")
            ax.set_title("n según CV (corral de %d pollos)" % n_corral)
            ax.grid(alpha=0.3)
            ax.legend()
            st.pyplot(fig)

        st.caption("Método: se pesan %d pollos al azar, se mide el CV, y n = (z·CV·(1+margen)/tolerancia)² con corrección por corral finito. "
                   "Validado por simulación con corrales reales y corrales agrandados a 425 pollos. Para corrales grandes es una aproximación: "
                   "conviene pesar completos 2 o 3 corrales para comprobarlo." % n_primera)
