import time
import streamlit as st
#Se importan los dos programas anteriores.

from servicios_gmail import conectar_gmail, obtener_correos_procesados
from motor_ia import configurar_ia, resumir_lote_correos, responder_chat

st.set_page_config(page_title="Asistente de Correos IA", page_icon='🤖', layout="centered")

# --- MEMORIA ---
if "memoria_correos" not in st.session_state:
    st.session_state.memoria_correos = ""
if "historial_chat" not in st.session_state:
    st.session_state.historial_chat = []
if "resumen_guardado" not in st.session_state:
    st.session_state.resumen_guardado = ""

st.title("Mi Asistente Inteligente de Correos")

# --- Barra Lateral ---
with st.sidebar:
    st.header("Configuración de la IA")
    api_key_usuario = st.text_input("Ingresa tu Gemini API Key: ", type="password")

    if api_key_usuario:
        configurar_ia(api_key_usuario)
    else:
        st.warning("Por favor ingresa tu Gemini API Key para usar al asistente.")
    
    st.markdown("---")
    st.header("Configuración de Extracción")

    opcion_tiempo = st.selectbox(
        "¿De qué periodo quieres leer los correos?",
        ("Últimos 10 minutos", "Última media hora (30 min)", "Última hora", "Todos los no leídos")
    )

    if st.button("Extraer Correos Nuevos"):
        if not api_key_usuario:
            st.error("Necesitas ingresar la API Key primero.")
        else:
            servicio = conectar_gmail()

            if servicio:
                ahora_segundos = int(time.time())
                consulta_base = "is:unread"

            if opcion_tiempo == "Últimos 10 minutos":
                consulta = f"{consulta_base} after:{ahora_segundos - (10 * 60)}"
            elif opcion_tiempo == "Última media hora (30 min)":
                consulta = f"{consulta_base} after:{ahora_segundos - (10 * 30)}"
            elif opcion_tiempo == "Última hora":
                consulta = f"{consulta_base} after:{ahora_segundos - (60 * 60)}"
            else:
                consulta = consulta_base
            
            with st.spinner("Conectando con Gmail y estrayendo datos..."):
                correos = obtener_correos_procesados(servicio, consulta, cantidad=5)

                if not correos:
                    st.warning("No tienes correos nuevos en ese periodo de tiempo.")
                else:
                    st.session_state.memoria_correos = ""
                    st.session_state.historial_chat = []

                    paquete_para_resumir = "Por favor, analiza el siguiente lote de correos. Dame un resumen EJECUTIVO de cada uno usando subtitulos, viñetas o enuméralos para separarlos:\n\n"

                    barra_progreso = st.progress(0)

                    for i, correo in enumerate(correos):
                        st.session_state.memoria_correos += f"\n[CORREO ID: {correo['id']}]\n{correo['texto']}\n"
                        paquete_para_resumir += f"--- CORREO {i + 1} ---\n{correo['texto']}\n\n"
                        barra_progreso.progress((i + 1) / len(correos))

                    st.info("Generando resumen de todos los correos...")

                    resumen_final = resumir_lote_correos(paquete_para_resumir)

                    st.session_state.resumen_guardado = resumen_final

                    st.success("¡Extracción completada! Ya puedes ir al chat a preguntar.")

# --- FRONTEND ---

# --> Se muestra el resumen si este existe en la memoria.
if st.session_state.resumen_guardado:
    with st.expander("Ver Resumen General de Correos", expanded=True):
        st.markdown(st.session_state.resumen_guardado)

st.write("---")
st.subheader("Chatea con tu bandeja de entrada")

for mensaje in st.session_state.historial_chat:
    with st.chat_message(mensaje["rol"]):
        st.markdown(mensaje["contenido"])

pregunta = st.chat_input("Escribe tu pregunta sobre los correos aquí...")

if pregunta:
    if st.session_state.memoria_correos == "":
        st.warning("Primero debes extraer los correos usando el menú lateral.")
    else:
        with st.chat_message("user"):
            st.markdown(pregunta)
        st.session_state.historial_chat.append({"rol": "user", "contenido": pregunta})

        with st.chat_message("assistant"):
            respuesta_ia = responder_chat(pregunta, st.session_state.memoria_correos)
            st.markdown(respuesta_ia)
            st.session_state.historial_chat.append({"rol": "assistant", "contenido": respuesta_ia})