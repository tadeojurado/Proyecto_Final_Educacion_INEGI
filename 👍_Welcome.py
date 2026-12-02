import streamlit as st
import pandas as pd
import dbconec as cxn


def render():
    st.set_page_config(page_title="Educación en México | Datos Reales INEGI", page_icon="🎓", layout="wide")
    st.title("🎓 Desigualdad Educativa y Escolaridad en México (Datos Oficiales INEGI)")
    st.markdown("### Proyecto Final — Extracción Web, Base de Datos Normalizada (MySQL) y Visualización")
    st.caption("Elaborado por: **Jurado Rodríguez José Javier Tadeo** y **Omar Antonio Porto Martínez**")
    st.divider()

    col1, col2 = st.columns([1.4, 1])
    with col1:
        st.subheader("📌 Problemática Social y Preguntas de Investigación")
        st.markdown("""
        A partir de los **Tabulados Interactivos oficiales del INEGI**, este proyecto analiza la evolución
        y desigualdad en la escolaridad de las 32 entidades federativas de México:

        1. **Evolución Histórica (2000–2025):** ¿Cuánto ha aumentado el grado promedio de escolaridad en cada entidad?
        2. **Brecha de Género:** ¿Existe diferencia en los años promedio de escolaridad entre hombres y mujeres por estado?
        3. **Desigualdad Regional:** ¿Qué distancia separa a los estados del Norte (como Baja California) de los del Sur-Sureste?
        4. **Proyección Educativa:** ¿Cómo evoluciona la esperanza de escolaridad en los ciclos recientes (2021/2022 a 2024/2025)?
        """)

    with col2:
        st.subheader("🗂️ Navegación de Dashboards")
        st.info("""
        Selecciona una página en el menú lateral izquierdo:
        * **1. 📈 Tendencias Educación:** Evolución histórica y brecha por sexo (2000–2025).
        * **2. 🏫 Comparaciones Estados:** Esperanza de escolaridad por ciclo escolar y Treemap regional.
        * **3. 📊 KPIs Rezago Escolar:** Ranking de rezago educativo, dispersión y tabla maestra.
        """)
        try:
            engine = cxn.get_db_engine()
            n1 = pd.read_sql("SELECT COUNT(*) AS c FROM grado_escolaridad_historica", engine)["c"][0]
            n2 = pd.read_sql("SELECT COUNT(*) AS c FROM esperanza_escolaridad_ciclo", engine)["c"][0]
            n3 = pd.read_sql("SELECT COUNT(*) AS c FROM indicadores_educativos_entidad", engine)["c"][0]
            st.success(f"Conectado a MySQL: **{n1 + n2 + n3 + 35} registros reales** cargados desde INEGI.")
        except Exception as e:
            st.warning(f"Ejecuta primero la Etapa 2 en main.py ({e})")


if __name__ == "__main__":
    render()