import streamlit as st
import pandas as pd
import plotly.express as px
import dbconec as cxn


@st.cache_data(ttl=3600)
def cargar_resumen_ejecutivo():
    engine = cxn.get_db_engine()
    q_esc = """
        SELECT e.nombre_entidad AS Entidad, e.region AS Region, g.anio, g.grado_escolaridad
        FROM grado_escolaridad_historica g
        INNER JOIN entidades e ON g.id_entidad = e.id_entidad
        INNER JOIN categorias_sexo s ON g.id_sexo = s.id_sexo
        WHERE s.descripcion_sexo = 'Total';
    """
    q_esp = """
        SELECT e.nombre_entidad AS Entidad, c.ciclo_escolar, c.esperanza_escolaridad
        FROM esperanza_escolaridad_ciclo c
        INNER JOIN entidades e ON c.id_entidad = e.id_entidad;
    """
    df_esc = pd.read_sql(q_esc, engine)
    df_esp = pd.read_sql(q_esp, engine)

    ult_anio = df_esc["anio"].max()
    ult_ciclo = df_esp["ciclo_escolar"].max()

    df_final = pd.merge(
        df_esc[df_esc["anio"] == ult_anio][["Entidad", "Region", "grado_escolaridad"]],
        df_esp[df_esp["ciclo_escolar"] == ult_ciclo][["Entidad", "esperanza_escolaridad"]],
        on="Entidad"
    )
    return df_final, ult_anio, ult_ciclo


def render():
    st.set_page_config(page_title="KPIs y Rezago Escolar | INEGI", page_icon="📊", layout="wide")
    st.title("📊 KPIs Ejecutivos y Diagnóstico de Rezago Escolar (Datos Reales INEGI)")
    st.divider()

    df, ult_anio, ult_ciclo = cargar_resumen_ejecutivo()

    prom_esc = df["grado_escolaridad"].mean()
    prom_esp = df["esperanza_escolaridad"].mean()
    max_estado = df.loc[df["grado_escolaridad"].idxmax()]
    min_estado = df.loc[df["grado_escolaridad"].idxmin()]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"Escolaridad Media ({ult_anio})", f"{prom_esc:.2f} años")
    c2.metric(f"Esperanza Media ({ult_ciclo})", f"{prom_esp:.2f} años")
    c3.metric(f"Mayor Escolaridad ({max_estado['Entidad']})", f"{max_estado['grado_escolaridad']:.2f} años")
    c4.metric(f"Mayor Rezago ({min_estado['Entidad']})", f"{min_estado['grado_escolaridad']:.2f} años")

    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("1. Top 10 Estados con Mayor Rezago (Menor Escolaridad)")
        top10_rezago = df.nsmallest(10, "grado_escolaridad").sort_values("grado_escolaridad", ascending=False)
        fig1 = px.bar(
            top10_rezago, x="grado_escolaridad", y="Entidad", orientation="h",
            text_auto=".2f", color="grado_escolaridad", color_continuous_scale="Reds_r",
            labels={"grado_escolaridad": "Grado Promedio (años)", "Entidad": "Entidad"}
        )
        st.plotly_chart(fig1, width="stretch")

    with col2:
        st.subheader("2. Relación: Escolaridad Actual vs. Esperanza Escolar")
        fig2 = px.scatter(
            df, x="grado_escolaridad", y="esperanza_escolaridad",
            color="Region", hover_name="Entidad", size="grado_escolaridad",
            labels={
                "grado_escolaridad": f"Grado Promedio ({ult_anio})",
                "esperanza_escolaridad": f"Esperanza Escolar ({ult_ciclo})"
            }
        )
        st.plotly_chart(fig2, width="stretch")

    st.divider()
    st.subheader("3. Tabla Oficial Consolidada por Entidad Federativa")
    st.dataframe(df.sort_values("grado_escolaridad", ascending=False), width="stretch", hide_index=True)


if __name__ == "__main__":
    render()