import streamlit as st
import pandas as pd
import plotly.express as px
import dbconec as cxn


@st.cache_data(ttl=3600)
def cargar_datos():
    engine = cxn.get_db_engine()
    query = """
        SELECT 
            e.nombre_entidad AS Entidad,
            e.region AS Region,
            s.descripcion_sexo AS Sexo,
            g.anio AS Anio,
            g.grado_escolaridad AS Grado_Escolaridad
        FROM grado_escolaridad_historica g
        INNER JOIN entidades e ON g.id_entidad = e.id_entidad
        INNER JOIN categorias_sexo s ON g.id_sexo = s.id_sexo
        ORDER BY e.nombre_entidad, g.anio;
    """
    return pd.read_sql(query, engine)


def render():
    st.set_page_config(page_title="Tendencias de Escolaridad | INEGI", page_icon="📈", layout="wide")
    st.title("📈 Evolución del Grado Promedio de Escolaridad (2000–2025)")
    st.divider()

    df = cargar_datos()

    c1, c2, c3 = st.columns(3)
    with c1:
        region_sel = st.selectbox("Región Geográfica:", ["Todas"] + sorted(df["Region"].unique().tolist()))
    df_f = df if region_sel == "Todas" else df[df["Region"] == region_sel]

    with c2:
        entidad_sel = st.selectbox("Entidad Federativa:", ["Todas"] + sorted(df_f["Entidad"].unique().tolist()))
    if entidad_sel != "Todas":
        df_f = df_f[df_f["Entidad"] == entidad_sel]

    with c3:
        sexo_sel = st.radio("Desglose por Sexo:", sorted(df["Sexo"].unique().tolist()), horizontal=True)

    df_linea = df_f[df_f["Sexo"] == sexo_sel]

    anios_disp = sorted(df_linea["Anio"].unique().tolist())
    anio_ini, anio_fin = anios_disp[0], anios_disp[-1]
    val_ini = df_linea[df_linea["Anio"] == anio_ini]["Grado_Escolaridad"].mean()
    val_fin = df_linea[df_linea["Anio"] == anio_fin]["Grado_Escolaridad"].mean()

    m1, m2, m3 = st.columns(3)
    m1.metric(f"Escolaridad Media ({anio_ini})", f"{val_ini:.2f} años")
    m2.metric(f"Escolaridad Media ({anio_fin})", f"{val_fin:.2f} años")
    m3.metric("Incremento en el Periodo", f"{(val_fin - val_ini):+.2f} años")

    st.divider()
    col1, col2 = st.columns([1.4, 1])

    with col1:
        st.subheader("1. Trayectoria Histórica por Entidad")
        fig1 = px.line(
            df_linea, x="Anio", y="Grado_Escolaridad", color="Entidad",
            markers=True, template="plotly_white",
            title=f"Grado promedio de escolaridad ({sexo_sel})"
        )
        fig1.update_xaxes(tickvals=anios_disp)
        st.plotly_chart(fig1, width="stretch")

    with col2:
        st.subheader("2. Brecha por Sexo en el Último Corte")
        df_ult = df_f[df_f["Anio"] == anio_fin].groupby(["Region", "Sexo"], as_index=False)["Grado_Escolaridad"].mean()
        fig2 = px.bar(
            df_ult, x="Region", y="Grado_Escolaridad", color="Sexo",
            barmode="group", text_auto=".2f",
            title=f"Comparativa Hombres vs. Mujeres ({anio_fin})"
        )
        st.plotly_chart(fig2, width="stretch")


if __name__ == "__main__":
    render()