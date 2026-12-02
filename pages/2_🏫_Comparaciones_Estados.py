import streamlit as st
import pandas as pd
import plotly.express as px
import dbconec as cxn


@st.cache_data(ttl=3600)
def cargar_esperanza():
    engine = cxn.get_db_engine()
    query = """
        SELECT 
            e.nombre_entidad AS Entidad,
            e.region AS Region,
            c.ciclo_escolar AS Ciclo_Escolar,
            c.esperanza_escolaridad AS Esperanza_Escolaridad
        FROM esperanza_escolaridad_ciclo c
        INNER JOIN entidades e ON c.id_entidad = e.id_entidad
        ORDER BY e.nombre_entidad, c.ciclo_escolar;
    """
    return pd.read_sql(query, engine)


def render():
    st.set_page_config(page_title="Comparaciones entre Estados | INEGI", page_icon="🏫", layout="wide")
    st.title("🏫 Comparación Interestatal: Esperanza de Escolaridad (INEGI)")
    st.divider()

    df = cargar_esperanza()
    estados = sorted(df["Entidad"].unique().tolist())
    defaults = [e for e in ["Baja California", "Ciudad de México", "Nuevo León", "Jalisco", "Oaxaca", "Chiapas"] if e in estados]

    seleccion = st.multiselect(
        "Selecciona hasta 8 entidades para comparar:",
        options=estados,
        default=defaults,
        max_selections=8
    )

    if not seleccion:
        st.warning("Selecciona al menos una entidad federativa.")
        return

    df_comp = df[df["Entidad"].isin(seleccion)]
    ultimo_ciclo = sorted(df["Ciclo_Escolar"].unique().tolist())[-1]

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("1. Evolución por Ciclo Escolar")
        fig1 = px.bar(
            df_comp, x="Ciclo_Escolar", y="Esperanza_Escolaridad", color="Entidad",
            barmode="group", title="Años esperados de escolaridad por ciclo"
        )
        st.plotly_chart(fig1, width="stretch")

    with col2:
        st.subheader(f"2. Ranking en el Ciclo {ultimo_ciclo}")
        df_ult = df_comp[df_comp["Ciclo_Escolar"] == ultimo_ciclo].sort_values("Esperanza_Escolaridad", ascending=True)
        fig2 = px.bar(
            df_ult, x="Esperanza_Escolaridad", y="Entidad", orientation="h",
            text_auto=".1f", color="Esperanza_Escolaridad", color_continuous_scale="Blues"
        )
        st.plotly_chart(fig2, width="stretch")

    st.divider()
    st.subheader(f"3. Mapa Jerárquico (Treemap) por Región — Ciclo {ultimo_ciclo}")
    df_tree = df[df["Ciclo_Escolar"] == ultimo_ciclo]
    fig3 = px.treemap(
        df_tree, path=["Region", "Entidad"], values="Esperanza_Escolaridad",
        color="Esperanza_Escolaridad", color_continuous_scale="Teal"
    )
    st.plotly_chart(fig3, width="stretch")


if __name__ == "__main__":
    render()