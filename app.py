"""
app.py - Cuántos pollos pesar. Calcula cuántos pollos pesar al azar en un corral según el CV de una primera muestra.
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

st.set_page_config(page_title="Cuántos pollos pesar", layout="centered", initial_sidebar_state="collapsed")

# Estilo minimalista: más aire, números grandes, textos secundarios en gris
st.markdown("""
<style>
.block-container {padding-top: 2.2rem; max-width: 820px;}
h1 {font-size: 1.8rem !important; font-weight: 600 !important; margin-bottom: 0;}
h4 {font-weight: 600 !important; margin-top: 0.4rem;}
[data-testid="stMetricValue"] {font-size: 1.7rem;}
[data-testid="stMetricLabel"] {color: #6b7280;}
button[role="tab"] {font-size: 0.95rem;}
</style>
""", unsafe_allow_html=True)

st.title("Cuántos pollos pesar")
st.caption("Calcula cuántos pollos pesar al azar en un corral para estimar su peso con la precisión que necesitas.")

# ---------------- Ajustes del método (escondidos para no saturar) ----------------
with st.expander("Ajustes del método"):
    a1, a2 = st.columns(2)
    tolerancia = a1.slider("Tolerancia ±%", 1.0, 10.0, rn.TOLERANCIA * 100, 0.5,
                           help="Qué tan cerca del promedio real debe quedar el promedio de los pollos pesados. 3 % = error de hasta 3 %.") / 100
    confianza = a2.slider("Confianza %", 80, 99, int(rn.CONFIANZA * 100), 1,
                          help="En cuántas veces de cada 100 el promedio debe quedar dentro de la tolerancia.") / 100
    margen = a1.slider("Margen de seguridad sobre el CV %", 0, 50, int(rn.MARGEN_CV * 100), 5,
                       help="El CV medido con pocos pollos es ruidoso: se le suma este porcentaje como seguro. Ej.: CV 10 % con margen 20 % se calcula como 12 %.") / 100
    n_primera = a2.number_input("Pollos de la primera muestra", 10, 200, rn.N_PRIMERA, 5,
                                help="Cuántos pollos se pesan primero para medir el CV. Cuentan dentro del total.")
st.caption("Ajustes actuales: ±%g %% · confianza %d %% · margen %d %% · primera muestra de %d pollos" %
           (tolerancia * 100, round(confianza * 100), round(margen * 100), n_primera))

tab_datos, tab_res, tab_graf, tab_ayuda = st.tabs(["1 · Datos", "2 · Resultado", "3 · Tabla y gráfico", "Ayuda"])

M_CV, M_PEGAR = "Escribo el CV", "Pego pesos"
M_PLANILLA, M_BALANZA = "Subo planilla (pesos a mano)", "Subo archivos de la balanza"

# =====================================================================
# 1 · DATOS
# =====================================================================
with tab_datos:
    n_corral = st.number_input("Pollos por corral", 10, 5000, 425, 5,
                               help="Cuántos pollos tiene cada corral de la unidad.")
    modo = st.radio("¿Cómo entregas la primera muestra?", [M_CV, M_PEGAR, M_PLANILLA, M_BALANZA],
                    horizontal=True, help="CV = desviación estándar / promedio: mide qué tan parejos son los pesos.")

    cv = None
    promedio = None           # peso promedio por pollo (kg), si se conoce
    n_muestra = n_primera     # pollos realmente pesados hasta ahora
    filas_c = []              # resumen por corral (solo si subes archivos)

    if modo == M_CV:
        st.caption("Escribe la variación de los pesos del lote (de un pesaje anterior o del día 0).")
        cv = st.number_input("CV del lote %", 1.0, 40.0, 10.0, 0.5,
                             help="CV bajo = pollos parejos; CV alto = pollos muy distintos.") / 100
        p = st.number_input("Peso promedio por pollo (kg), opcional", 0.0, 10.0, 0.0, 0.05,
                            help="Si lo escribes, también se estima el peso total del corral. Déjalo en 0 si no lo conoces.")
        promedio = p if p > 0 else None

    elif modo == M_PEGAR:
        st.caption("Pega solo los pesos en kg de unos 30 pollos de un solo corral, uno por línea.")
        with st.expander("Ver ejemplo"):
            st.code("2,150\n2,543\n2,694\n2,324\n... (hasta 30 pesos)", language=None)
            st.caption("Con coma o punto decimal. Sin nombres ni títulos: solo números.")
        texto = st.text_area("Pesos (kg)", height=130, label_visibility="collapsed", placeholder="2,150\n2,543\n...")
        pesos, malos = lc.leer_pesos(texto)
        if malos:
            st.warning("No entendí: " + ", ".join(malos[:5]) + ". Aquí solo van números.")
        if len(pesos) >= 2:
            cv = rn.cv_de_muestra(pesos)
            promedio = statistics.mean(pesos)
            n_muestra = len(pesos)
            st.success("%d pollos leídos · promedio %s kg · CV %.1f %%" % (len(pesos), lc.miles(promedio, 3), cv * 100))

    else:
        a_mano = modo == M_PLANILLA
        if a_mano:
            st.caption("Sube un CSV con los pesos (kg) que anotaste. En Excel: Guardar como → CSV.")
            with st.expander("Ver formatos aceptados"):
                st.markdown("**Larga:** una fila por pollo (el nombre del corral se repite, es normal).")
                st.code("corral;peso_kg\nC1;2,150\nC1;2,543\nC2;2,324\nC2;2,124", language=None)
                st.markdown("**Ancha:** una columna por corral, con el nombre arriba y los pesos debajo.")
                st.code("C1;C2;C3\n2,150;2,324;2,567\n2,543;2,124;2,719", language=None)
                st.caption("Separador: coma, punto y coma o tabulación. Decimal: punto o coma.")
            archivos = st.file_uploader("Planilla CSV", type=["csv", "txt"], accept_multiple_files=True,
                                        label_visibility="collapsed",
                                        help="Los archivos se leen en tu sesión y no se guardan.")
        else:
            st.caption("Sube los archivos de pesos individuales tal como los exporta la balanza, sin modificarlos.")
            archivos = st.file_uploader("Archivos de la balanza", type=["csv", "txt"], accept_multiple_files=True,
                                        label_visibility="collapsed",
                                        help="Cada archivo puede traer uno o varios corrales. Los archivos se leen en tu sesión y no se guardan.")
        corrales = []
        for a in archivos or []:
            corrales += leer_planilla(a.getvalue()) if a_mano else leer_balanza(a.getvalue())
        filas_c = lc.resumen_corrales(corrales, n_corral, tolerancia, confianza, margen, n_primera)
        if archivos and not filas_c:
            st.warning("No encontré corrales con pesos en esos archivos. Revisa el formato (pestaña Ayuda).")
        if filas_c:
            st.success("%d corrales leídos." % len(filas_c))
            if any(f["pollos"] < n_primera for f in filas_c):
                st.warning("Hay corrales con menos de %d pollos pesados: su CV es poco confiable." % n_primera)
            regla = st.radio("CV del lote", ["Promedio de los corrales", "El corral más variable"], horizontal=True,
                             help="Cuál CV usar para el n del lote. El más variable es más seguro; el promedio es más ajustado.")
            cvs = [f["cv"] for f in filas_c]
            cv = statistics.mean(cvs) if regla == "Promedio de los corrales" else max(cvs)
            promedio = statistics.mean(f["promedio"] for f in filas_c)
            n_muestra = int(round(statistics.mean(f["pollos"] for f in filas_c)))
            st.caption("CV del lote usado: %.1f %%. Mira el resultado en la pestaña **2 · Resultado**." % (cv * 100))

# =====================================================================
# 2 · RESULTADO
# =====================================================================
n_total = None
if cv is not None:
    n_total = lc.n_para_cv(cv, n_corral, tolerancia, confianza, margen, n_primera)
    n_sin = lc.n_sin_margen(cv, n_corral, tolerancia, confianza, n_primera)

with tab_res:
    if cv is None:
        st.info("Primero entrega la primera muestra en la pestaña **1 · Datos**.")
    else:
        faltan = max(0, n_total - n_muestra)
        st.markdown("#### Cuántos pollos pesar")
        st.success("Con un CV de **%.1f %%**, pesa **%d de los %d pollos** del corral (%.1f %%). "
                   "Como ya pesaste %d, **faltan %d**." % (cv * 100, n_total, n_corral, 100.0 * n_total / n_corral, n_muestra, faltan))
        c1, c2, c3 = st.columns(3)
        c1.metric("Pollos a pesar (total)", n_total, help="Incluye los de la primera muestra.")
        c2.metric("Faltan por pesar", faltan, help="Total menos los pollos ya pesados.")
        c3.metric("% del corral", "%.1f %%" % (100.0 * n_total / n_corral))
        st.caption("Sin el margen de seguridad serían %d pollos." % n_sin)
        if n_total >= n_corral:
            st.warning("Con este CV habría que pesar todo el corral.")

        if promedio is not None:
            st.divider()
            st.markdown("#### Peso estimado del corral")
            err_ahora = lc.error_relativo(cv, n_muestra, n_corral, confianza)
            total, minimo, maximo = lc.peso_corral(promedio, n_corral, tolerancia)
            p1, p2, p3 = st.columns(3)
            p1.metric("Promedio por pollo", "%s kg" % lc.miles(promedio, 3))
            p2.metric("Peso total del corral", "%s kg" % lc.miles(total),
                      help="Promedio por pollo × %d pollos." % n_corral)
            p3.metric("Rango (±%g %%)" % (tolerancia * 100), "%s – %s kg" % (lc.miles(minimo), lc.miles(maximo)),
                      help="Rango esperado si pesas los %d pollos recomendados." % n_total)
            st.caption("Con los %d pollos pesados hasta ahora, el peso real podría estar entre %s y %s kg (±%.1f %%). "
                       "Al completar los %d recomendados, el error baja a ±%g %%. Es una estimación, no un pesaje completo." %
                       (n_muestra, lc.miles(total * (1 - err_ahora)), lc.miles(total * (1 + err_ahora)), err_ahora * 100,
                        n_total, tolerancia * 100))

        if filas_c:
            st.divider()
            st.markdown("#### Detalle por corral")
            st.table([{"Corral": f["corral"], "Pollos": f["pollos"], "Promedio (kg)": "%.3f" % f["promedio"],
                       "Peso del corral (kg)": lc.miles(f["promedio"] * n_corral),
                       "CV": "%.1f %%" % (f["cv"] * 100), "n total": f["n_total"], "Faltan": f["faltan"]} for f in filas_c])
            st.caption("Peso del corral = promedio × %d pollos. «Faltan» = n total menos los pollos pesados de ese corral." % n_corral)

# =====================================================================
# 3 · TABLA Y GRÁFICO
# =====================================================================
with tab_graf:
    filas = lc.tabla_cv(n_corral, tolerancia, confianza, margen, n_primera)

    st.markdown("#### n según el CV (corral de %d pollos)" % n_corral)
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.tick_params(labelsize=9)
    ax.plot([f["cv"] * 100 for f in filas], [f["n_total"] for f in filas], color="#1f77b4", linewidth=2, label="n recomendado")
    ax.axhline(n_primera, color="gray", linestyle=":", label="Primera muestra (%d)" % n_primera)
    if cv is not None:
        ax.scatter([cv * 100], [n_total], color="#d62728", zorder=3, s=60, label="Tu lote: %d pollos" % n_total)
        ax.annotate("%d" % n_total, (cv * 100, n_total), textcoords="offset points", xytext=(8, -14), color="#d62728")
    ax.set_xlabel("CV medido (%)", fontsize=9)
    ax.set_ylabel("Pollos a pesar (total)", fontsize=9)
    ax.grid(alpha=0.25)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    fig.tight_layout()
    st.pyplot(fig)
    st.caption("La línea azul es el n recomendado para cada CV%s. La gris es la primera muestra. Más CV = más pollos." %
               (" y el punto rojo es tu lote" if cv is not None else ""))

    with st.expander("Ver tabla CV → n total"):
        st.table([{"CV medido": "%.1f %%" % (f["cv"] * 100), "n total": f["n_total"],
                   "Faltan": f["faltan"], "% del corral": "%.1f %%" % f["porcentaje"]} for f in filas])
        st.caption("Busca la fila de tu CV. «Faltan» descuenta los %d pollos de la primera muestra." % n_primera)
        csv = "cv_medido_pct,n_total,faltan,porcentaje_del_corral\n" + "\n".join(
            "%.1f,%d,%d,%.1f" % (f["cv"] * 100, f["n_total"], f["faltan"], f["porcentaje"]) for f in filas)
        st.download_button("Descargar tabla (CSV)", csv, "n_segun_cv.csv", "text/csv")

# =====================================================================
# AYUDA
# =====================================================================
with tab_ayuda:
    with st.expander("¿Qué es el CV?", expanded=True):
        st.write("Es la desviación estándar dividida por el promedio, en %. Mide qué tan parejos son los pesos: "
                 "CV bajo = pollos parejos (hay que pesar pocos); CV alto = pollos muy distintos (hay que pesar más).")
    with st.expander("¿Qué formato tienen los datos?"):
        st.markdown("**Escribo el CV:** solo un número en %. Opcional: el peso promedio por pollo.")
        st.markdown("**Pego pesos:** solo números (kg), uno por línea, de un solo corral.")
        st.markdown("**Planilla:** CSV con columnas `corral` y `peso_kg` (una fila por pollo), o una columna por corral.")
        st.markdown("**Balanza:** archivos de pesos individuales tal como los exporta la balanza (texto con tabulaciones, "
                    "una fila por pollo, con el peso en la 4.ª columna; un archivo puede traer varios corrales).")
    with st.expander("¿Cómo leer los resultados?"):
        st.markdown("- **Pollos a pesar (total):** cuántos pollos pesar en el corral, contando los de la primera muestra.")
        st.markdown("- **Faltan:** el total menos los que ya pesaste.")
        st.markdown("- **Peso del corral:** promedio por pollo × pollos del corral. Es una estimación con la muestra.")
        st.markdown("- **Error:** qué tan lejos podría estar el valor real. Baja al pesar más pollos.")
    with st.expander("¿Cómo se calcula?"):
        st.write("Se pesan unos 30 pollos al azar, se mide el CV y n = (z · CV · (1 + margen) / tolerancia)², con corrección "
                 "porque el corral es finito. El margen de seguridad cubre que el CV medido con pocos pollos es ruidoso. "
                 "Validado por simulación con corrales reales y agrandados a 425 pollos.")
    with st.expander("Cuidados"):
        st.markdown("- Los pollos deben elegirse **realmente al azar**.")
        st.markdown("- Machos y hembras mezclados suben el CV: la app lo mide y ajusta el n.")
        st.markdown("- En corrales muy grandes es una aproximación: conviene pesar completos 2 o 3 corrales para comprobarla.")
