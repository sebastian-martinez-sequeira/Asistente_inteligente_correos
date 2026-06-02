import google.generativeai as genai

def configurar_ia(api_key):
    genai.configure(api_key=api_key)

def resumir_lote_correos(paquete_correos):
    try:
        modelo = genai.GenerativeModel('gemini-2.5-flash')
        respuesta = modelo.generate_content(paquete_correos)
        return respuesta.text
    except Exception as error:
        return f"Error en la IA al resumir: {error}"

def responder_chat(pregunta, contexto_correos):
    try:
        modelo = genai.GenerativeModel('gemini-2.5-flash')
        prompt_chat = f"""
        Eres un asistente personal altamente eficiente. Responde basándote UNICAMENTE en la siguiente información. Si no tienes el dato, indícalo.

        CORREOS EXTRAÍDOS:
        {contexto_correos}

        PREGUNTA DEL USUARIO: {pregunta}
        """
        respuesta = modelo.generate_content(prompt_chat)
        return respuesta.text
    except Exception as error:
        return f"Error en la IA durante el chat: {error}"