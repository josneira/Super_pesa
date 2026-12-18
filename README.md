# Cuántos pollos pesar (n según CV)

App sencilla que dice **cuántos pollos pesar al azar en un corral** para que el promedio de la muestra quede cerca del promedio real (por defecto ±3 % con 95 % de confianza).

Funciona en dos pasos: se pesan unos 30 pollos al azar, con ellos se mide el **CV** (qué tan parejos son los pesos) y la app calcula cuántos pollos pesar en total.

## Cómo instalar
Necesitas Python. Una sola vez:

    py -m pip install -r requirements.txt

## Cómo correr
En una terminal, dentro de esta carpeta:

    py -m streamlit run app.py

Se abre una página en el navegador. Los archivos que subes se leen en tu sesión y no se guardan.

## Cómo usarla, paso a paso
1. Escribe cuántos **pollos tiene cada corral**.
2. Elige cómo entregas el CV:
   - **Escribo el CV**: lo anotas tú (ej. 10 %).
   - **Pego los pesos**: pegas los pesos (kg) de los primeros ~30 pollos.
   - **Subo una planilla con pesos anotados a mano**: subes un CSV con los pesos que anotaste (ver "Formato de la planilla a mano"). Se calcula el CV de cada corral.
   - **Subo archivos de la balanza**: subes uno o varios CSV de pesos individuales. Cada corral se toma como su primera muestra y se calcula su CV. Para el lote puedes usar el promedio de los corrales o el corral más variable.
3. Lee las tarjetas: **n total** a pesar, **cuántos faltan** (los primeros ya cuentan), **% del corral** y cuánto sería **sin el margen**.
4. Mira la tabla (CV → n) y el gráfico. Puedes descargar la tabla en CSV.

Para probar sin datos propios, sube `ejemplo/ejemplo_balanza.csv` (3 corrales con datos **inventados**).

## Formato de la planilla a mano
Un CSV (en Excel: *Guardar como → CSV*). Dos formas, con ejemplos en la carpeta `ejemplo/`:
- **Larga** (`planilla_a_mano_larga.csv`): columnas `corral` y `peso_kg`, una fila por pollo.
- **Ancha** (`planilla_a_mano_ancha.csv`): una columna por corral, con el nombre arriba y los pesos debajo.

Separador: coma, punto y coma o tabulación. Decimal: punto o coma. Los datos de ejemplo son **inventados**.

## Formato de los archivos de la balanza
Texto con tabulaciones (normalmente UTF-16). Cada corral empieza con una línea `Archivo:<TAB>nombre del corral ...`, sigue la fila de títulos y luego una fila por pollo, con el peso en kg en la 4.ª columna. Un archivo puede traer varios corrales.

## Qué significa cada control (barra lateral)
- **Tolerancia ±%**: error aceptado entre el promedio de la muestra y el real (3 % por defecto).
- **Confianza %**: en cuántas veces de cada 100 el promedio debe quedar dentro de la tolerancia (95 % por defecto).
- **Margen de seguridad sobre el CV**: el CV medido con 30 pollos es ruidoso, así que se le suma un seguro (+20 %). Ej.: CV 10 % se calcula como 12 %.
- **Pollos de la primera muestra**: cuántos se pesan primero para medir el CV (30).

## De dónde salen los números
`recomendar_n.py`: n = (z · CV · (1 + margen) / tolerancia)², con corrección porque el corral es finito. Ejemplo: CV 10 %, corral de 425 -> 54 pollos. Para probarlo: `py pruebas.py`.

## Cuidado
- Es una aproximación, sobre todo para corrales muy grandes. Conviene pesar completos 2 o 3 corrales para comprobarla.
- El muestreo debe ser realmente al azar.
- No subas a este repositorio archivos de datos: `.gitignore` bloquea los CSV y Excel (salvo el de ejemplo).
