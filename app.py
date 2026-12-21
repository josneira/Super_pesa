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
    # ---- Explicación del formato según lo que elegiste ----
    if modo == "Escribo el CV":
        col_b.info("**Qué hacer:** escribe el CV del lote en %. El CV es la variación de los pesos: "
                   "CV bajo = pollos parejos; CV alto = pollos muy distintos. "
                   "Lo puedes sacar de un pesaje anterior o del día 0. Si no lo conoces, usa la opción de pegar los pesos.")
    elif modo == "Pego los pesos de la primera muestra":
        col_b.info("**Qué pegar:** solo los **pesos en kg** de los primeros ~30 pollos de **un solo corral**, "
                   "**uno por línea**. Con coma o punto decimal. **No pegues nombres ni títulos** (ni 'corral', ni 'kg'), solo números.")
        col_b.code("2,150\n2,543\n2,694\n2,324\n... (hasta 30 pesos)", language=None)
    elif modo == "Subo una planilla con pesos anotados a mano":
        col_b.info("**Qué subir:** un archivo **CSV** con los pesos (kg) que anotaste. En Excel: *Archivo → Guardar como → CSV*. "
                   "Sirve cualquiera de estas dos formas:")
        col_b.markdown("**Forma 1 (larga):** una fila por pollo, con el corral y su peso. El nombre se repite en cada fila, es normal.")
        col_b.code("corral;peso_kg\nC1;2,150\nC1;2,543\nC1;2,694\nC2;2,324\nC2;2,124", language=None)
        col_b.markdown("**Forma 2 (ancha):** una columna por corral. El nombre va una sola vez arriba y los pesos debajo.")
        col_b.code("C1;C2;C3\n2,150;2,324;2,567\n2,543;2,124;2,719\n2,694;2,434;2,152", language=None)
        col_b.caption("El separador puede ser coma, punto y coma o tabulación. Cada corral debería tener unos 30 pesos.")
    else:
        col_b.info("**Qué subir:** los archivos de pesos individuales **tal como los exporta la balanza**, sin modificarlos. "
                   "Cada archivo puede traer uno o varios corrales. Se detecta el nombre del corral y los pesos (kg) automáticamente.")
        col_b.caption("Si tus pesos los anotas a mano, elige mejor la opción de la planilla.")

    cv = None
    promedio = None          # peso promedio por pollo (kg), si se conoce
    n_muestra = n_primera    # pollos realmente pesados hasta ahora
    if modo == "Escribo el CV":
        cv = col_b.number_input("CV del lote %", 1.0, 40.0, 10.0, 0.5,
                                help="Variación de los pesos del lote, en %. Se puede sacar del día 0 o de un pesaje anterior.") / 100
        prom_txt = col_b.number_input("Peso promedio por pollo (kg), opcional", 0.0, 10.0, 0.0, 0.05,
                                      help="Si lo escribes, la app también estima el peso total del corral. Déjalo en 0 si no lo conoces.")
        promedio = prom_txt if prom_txt > 0 else None

    elif modo == "Pego los pesos de la primera muestra":
        texto = col_b.text_area("Pesos en kg (uno por línea o separados por espacio)", height=120,
                                help="Pega los pesos de los primeros pollos pesados al azar en el corral. Con 30 pollos basta.")
        pesos, malos = lc.leer_pesos(texto)
        if malos:
            col_b.warning("No entendí: " + ", ".join(malos[:5]))
        if len(pesos) >= 2:
            cv = rn.cv_de_muestra(pesos)
            promedio = statistics.mean(pesos)
            n_muestra = len(pesos)
            col_b.info("Pollos leídos: %d. Promedio: %.3f kg. CV medido: %.1f %%." % (len(pesos), promedio, cv * 100))
        else:
            col_b.info("Faltan pesos (se necesitan al menos 2).")

    else:
        a_mano = modo == "Subo una planilla con pesos anotados a mano"
        if a_mano:
            archivos = col_b.file_uploader("Planilla CSV con los pesos", type=["csv", "txt"], accept_multiple_files=True,
                                           help="CSV con dos columnas (corral, peso_kg) o con una columna por corral. Separador coma, punto y coma o tabulación; decimal con punto o coma. Desde Excel: Guardar como CSV. No se guarda nada.")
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
                       "Peso estimado del corral (kg)": lc.miles(f["promedio"] * n_corral),
                       "CV": "%.1f %%" % (f["cv"] * 100), "n total": f["n_total"], "Faltan": f["faltan"]} for f in filas_c])
            st.caption("**Peso estimado del corral** = promedio por pollo × pollos del corral (%d). Es una estimación hecha con la muestra pesada." % n_corral)
            if any(f["pollos"] < n_primera for f in filas_c):
                st.warning("Hay corrales con menos de %d pollos pesados: su CV es poco confiable." % n_primera)
            regla = col_b.radio("CV del lote", ["Promedio de los corrales", "El corral más variable"],
                                help="Cuál CV usar para el n del lote. El más variable es más seguro; el promedio es más ajustado.")
            cvs = [f["cv"] for f in filas_c]
            cv = statistics.mean(cvs) if regla == "Promedio de los corrales" else max(cvs)
            promedio = statistics.mean(f["promedio"] for f in filas_c)
            n_muestra = int(round(statistics.mean(f["pollos"] for f in filas_c)))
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

        st.success("**En simple:** con un CV de **%.1f %%**, hay que pesar **%d pollos** de los %d del corral (%.1f %%). "
                   "Como ya pesaste %d en la primera muestra, **faltan %d**. Si pesas menos, el promedio de la muestra puede alejarse "
                   "más de ±%g %% del promedio real." % (cv * 100, n_total, n_corral, 100.0 * n_total / n_corral,
                                                         n_primera, max(0, n_total - n_primera), tolerancia * 100))

        # ---- Peso estimado del corral (si se conoce el promedio por pollo) ----
        if promedio is not None:
            st.markdown("### Peso estimado del corral")
            err_ahora = lc.error_relativo(cv, n_muestra, n_corral, confianza)
            err_meta = tolerancia
            total, minimo, maximo = lc.peso_corral(promedio, n_corral, err_meta)
            p1, p2, p3, p4 = st.columns(4)
            p1.metric("Peso promedio por pollo", "%s kg" % lc.miles(promedio, 3),
                      help="Promedio de los pollos pesados en la muestra.")
            p2.metric("Peso total del corral", "%s kg" % lc.miles(total),
                      help="Promedio por pollo × %d pollos del corral." % n_corral)
            p3.metric("Rango si pesas el n recomendado", "%s – %s kg" % (lc.miles(minimo), lc.miles(maximo)),
                      help="Peso total ± %g %% (la tolerancia). Es el margen de error esperado si pesas los %d pollos recomendados." % (tolerancia * 100, n_total))
            p4.metric("Error con lo pesado hasta ahora", "± %.1f %%" % (err_ahora * 100),
                      help="Qué tan lejos podría estar el promedio con los %d pollos que llevas pesados (con %d %% de confianza)." % (n_muestra, round(confianza * 100)))
            st.caption("**En simple:** si el promedio de los pollos pesados es %s kg y el corral tiene %d pollos, el corral pesaría unos **%s kg**. "
                       "Con los %d pollos pesados hasta ahora, el valor real podría estar entre %s y %s kg (± %.1f %%). "
                       "Al completar los %d pollos recomendados, el error esperado baja a ± %g %%: entre %s y %s kg. "
                       "Es una estimación, no un pesaje del corral completo." %
                       (lc.miles(promedio, 3), n_corral, lc.miles(total), n_muestra,
                        lc.miles(total * (1 - err_ahora)), lc.miles(total * (1 + err_ahora)), err_ahora * 100,
                        n_total, tolerancia * 100, lc.miles(minimo), lc.miles(maximo)))

        filas = lc.tabla_cv(n_corral, tolerancia, confianza, margen, n_primera)

        izq, der = st.columns([1, 1])
        with izq:
            st.write("**Tabla: CV medido → n total** (corral de %d pollos)" % n_corral)
            fila_cercana = min(filas, key=lambda f: abs(f["cv"] - cv))
            st.caption("**Cómo leerla:** cada fila es un CV que podrías medir con tus primeros pollos. "
                       "**n total** = cuántos pollos pesar en total (incluye los de la primera muestra). "
                       "**Faltan** = n total menos los %d ya pesados. **%% del corral** = qué parte del corral es ese n. "
                       "Busca la fila de tu CV: por ejemplo, con %.1f %% hay que pesar %d pollos. "
                       "Mientras más disparejos los pollos (CV más alto), más hay que pesar." %
                       (n_primera, fila_cercana["cv"] * 100, fila_cercana["n_total"]))
            st.table([{"CV medido": "%.1f %%" % (f["cv"] * 100), "n total": f["n_total"],
                       "Faltan": f["faltan"], "% del corral": "%.1f %%" % f["porcentaje"]} for f in filas])
            csv = "cv_medido_pct,n_total,faltan,porcentaje_del_corral\n" + "\n".join(
                "%.1f,%d,%d,%.1f" % (f["cv"] * 100, f["n_total"], f["faltan"], f["porcentaje"]) for f in filas)
            st.download_button("Descargar tabla (CSV)", csv, "n_segun_cv.csv", "text/csv")
        with der:
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.plot([f["cv"] * 100 for f in filas], [f["n_total"] for f in filas], color="#1f77b4", label="n con margen")
            ax.scatter([cv * 100], [n_total], color="#d62728", zorder=3, s=60, label="Tu lote: CV %.1f %% → n = %d" % (cv * 100, n_total))
            ax.annotate("%d pollos" % n_total, (cv * 100, n_total), textcoords="offset points", xytext=(8, -14), color="#d62728")
            ax.axhline(n_primera, color="gray", linestyle=":", label="Primera muestra (%d)" % n_primera)
            ax.set_xlabel("CV medido (%)")
            ax.set_ylabel("n total de pollos a pesar")
            ax.set_title("n según CV (corral de %d pollos)" % n_corral)
            ax.grid(alpha=0.3)
            ax.legend()
            st.pyplot(fig)
            st.caption("**Cómo leerlo:** abajo está el CV medido (qué tan disparejos son los pesos) y a un lado cuántos pollos hay que pesar en total. "
                       "La **línea azul** es lo que recomienda la app para cada CV. El **punto rojo** es tu lote. "
                       "La **línea punteada gris** es la primera muestra (%d pollos): nunca se baja de ahí. "
                       "La curva sube porque, mientras más distintos son los pollos, más hay que pesar para que el promedio sea confiable." % n_primera)

        st.caption("Método: se pesan %d pollos al azar, se mide el CV, y n = (z·CV·(1+margen)/tolerancia)² con corrección por corral finito. "
                   "Validado por simulación con corrales reales y corrales agrandados a 425 pollos. Para corrales grandes es una aproximación: "
                   "conviene pesar completos 2 o 3 corrales para comprobarlo." % n_primera)
