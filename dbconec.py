import streamlit as st
from sqlalchemy import create_engine

CONFIG_DB = {
    "user": "root",
    "pass": "12345678",
    "server": "localhost",
    "port": 3306,
    "bd": "educacion_inegi_bd"
}


@st.cache_resource(ttl=3600)
def get_db_engine():
    try:
        cadena = (
            f"mysql+mysqlconnector://{CONFIG_DB['user']}:"
            f"{CONFIG_DB['pass']}@{CONFIG_DB['server']}:{CONFIG_DB['port']}"
            f"/{CONFIG_DB['bd']}"
        )
        engine = create_engine(cadena)
        return engine
    except Exception as e:
        st.error(f"No se pudo conectar a la base de datos MySQL: {e}")
        st.stop()