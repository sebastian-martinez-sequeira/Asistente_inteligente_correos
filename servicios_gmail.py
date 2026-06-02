import os.path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import base64

# --> Configuración Base
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

# --- Funcion para conectar con Gmail y controlar los Tokens ---
def conectar_gmail():
    creds = None # --> Guardara nuestro pase para usar la API.
    #Si nuestro pase esta activo y no hay necesidad de refrescarlo, entraremos de una usando este.
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    #En el caso en que nuestro pase haya expirado o ni siquiera lo tengamos aca es donde se valida o se crea.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flujo = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flujo.run_local_server(port = 8080, prompt='consent')
        
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    
    #Aca es donde ocurre la conexión.
    try:
        servicio = build('gmail', 'v1', credentials=creds)
        return servicio
    except Exception as error:
        print(f"Error en la conexión: {error}")
        return None

# --- Función para decodificar los correos que se vayan a resumir ---
def extraer_texto_cuerpo(payload):
    """
    La función extrae el cuerpo del correo, ahora siendo capaz de trabajar
    con distintas estructuras de correos.
    """

    #1. Si el cuerpo del correo tiene datos directamente (Caso de texto plano)
    if 'data' in payload.get('body', {}):
        datos_codificados = payload['body']['data']
        return base64.urlsafe_b64decode(datos_codificados).decode('utf-8')
    
    #2. Caso en donde el correo tenga varias partes. (Caso Multipart)
    partes = payload.get('parts', [])
    cuerpo_encontrado = ""

    #Se busca en el correo texto plano por todas partes.
    for parte in partes:
        mime_type = parte.get('mimeType') # --> variable que nos devuelve el tipo en cada parte del cuerpo del correo.

        # Si se encuentra texto plano entonces se devuelve de inmediato.
        if mime_type == 'text/plain':
            data = parte.get('body', {}).get('data')
            if data:
                return base64.urlsafe_b64decode(data).decode('utf-8')
        
        #Si la parte tiene sub-partes entonces hacemos un llamado recursivo para escavar mas profundo en el correo.
        elif 'parts' in parte:
            resultado_interno = extraer_texto_cuerpo(parte)
            if resultado_interno != "Sin contenido legible":
                return resultado_interno
        
        #Si no se encuentra texto plano, se guarda el HTML como "Plan B"
        elif mime_type == 'text/html' and not cuerpo_encontrado:
            data = parte.get('body', {}).get('data')
            if data:
                cuerpo_encontrado = base64.urlsafe_b64decode(data).decode('utf-8')
    
    return cuerpo_encontrado if cuerpo_encontrado else "Sin contenido legible"

# --- Función para armar el paquete de correos ---
def obtener_correos_procesados(servicio, consulta, cantidad=5):
    try:
        respuesta = servicio.users().messages().list(userId='me', maxResults=cantidad, q=consulta).execute()
        mensajes = respuesta.get('messages', [])

        correos_extraidos = []
        for mensaje in mensajes:
            detalle = servicio.users().messages().get(userId='me', id=mensaje['id'], format='full').execute()
            payload = detalle.get('payload', {})
            texto_limpio = extraer_texto_cuerpo(payload)

            # Se guarda el ID y el texto limpio dentro de un diccionario.
            correos_extraidos.append(
                {
                    'id': mensaje['id'],
                    'texto': texto_limpio
                }
            )
        return correos_extraidos
    except Exception as error:
        print(f"Error al obtener correos: {error}")
        return []
