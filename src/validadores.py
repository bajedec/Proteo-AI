"""Validadores de dominio y entrada para Proteo-AI."""

LONGITUD_MINIMA_PROMPT = 3
LONGITUD_MAXIMA_PROMPT = 300
EXTENSIONES_PERMITIDAS = (".png", ".jpg", ".jpeg")
TOLERANCIA_RDP_MINIMA = 0.1
TOLERANCIA_RDP_MAXIMA = 10.0
GROSOR_LINEA_MINIMO = 0.25
GROSOR_LINEA_MAXIMO = 10.0
TAMANO_MAXIMO_BYTES = 10 * 1024 * 1024  # 10 MB maximo para imagenes
MODOS_PROCESAMIENTO = ("planos", "anime")
PERFILES_ANIME = ("portrait", "character", "background", "general")
SEED_MAXIMO = 2**32 - 1

# Rangos publicados por los controles del Space per58t/proteo-anime-api
STEPS_MINIMO = 10
STEPS_MAXIMO = 50
STRENGTH_MINIMO = 0.10
STRENGTH_MAXIMO = 1.00
GUIDANCE_SCALE_MINIMO = 1.00
GUIDANCE_SCALE_MAXIMO = 15.00
CONTROLNET_SCALE_MINIMO = 0.00
CONTROLNET_SCALE_MAXIMO = 1.50


def validar_prompt(prompt):
    """Devuelve el prompt sin espacios sobrantes o lanza ValueError."""
    if not isinstance(prompt, str):
        raise ValueError("El prompt debe ser texto")
    prompt_limpio = prompt.strip()
    if len(prompt_limpio) < LONGITUD_MINIMA_PROMPT:
        raise ValueError("El prompt es demasiado corto")
    if len(prompt_limpio) > LONGITUD_MAXIMA_PROMPT:
        raise ValueError("El prompt es demasiado largo")
    return prompt_limpio


def validar_extension(nombre_archivo):
    """Verifica que el archivo sea una imagen permitida."""
    if not isinstance(nombre_archivo, str):
        raise ValueError("El nombre de archivo debe ser texto")
    nombre_minusculas = nombre_archivo.lower()
    if not nombre_minusculas.endswith(EXTENSIONES_PERMITIDAS):
        raise ValueError("Extension de archivo no permitida")
    if nombre_minusculas in EXTENSIONES_PERMITIDAS:
        raise ValueError("El archivo debe tener un nombre antes de la extension")
    return nombre_archivo


def validar_tamano_archivo(tamano_bytes):
    """Verifica que el peso del archivo en bytes no exceda el limite permitido."""
    if not isinstance(tamano_bytes, (int, float)) or isinstance(tamano_bytes, bool):
        raise ValueError("El tamano del archivo debe ser un numero")
    if tamano_bytes == 0:
        raise ValueError("El archivo enviado esta vacio; el tamano debe ser mayor a 0 bytes")
    if tamano_bytes < 0:
        raise ValueError("El tamano del archivo debe ser mayor a 0 bytes")
    if tamano_bytes > TAMANO_MAXIMO_BYTES:
        raise ValueError("El archivo excede el tamano maximo permitido (10 MB)")
    return tamano_bytes


def validar_tolerancia_rdp(valor):
    """Valida que la tolerancia RDP sea un numero dentro del rango permitido."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError("La tolerancia debe ser un numero")
    if not TOLERANCIA_RDP_MINIMA <= valor <= TOLERANCIA_RDP_MAXIMA:
        raise ValueError("Tolerancia fuera de rango")
    return valor


def validar_grosor_linea(valor):
    """Valida que el grosor de linea CAD/SVG este dentro del rango permitido."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError("El grosor de linea debe ser un numero")
    if not GROSOR_LINEA_MINIMO <= valor <= GROSOR_LINEA_MAXIMO:
        raise ValueError("Grosor de linea fuera de rango")
    return float(valor)


def validar_modo_procesamiento(modo):
    """Valida que el modo de procesamiento sea 'planos' o 'anime'."""
    if not isinstance(modo, str):
        raise ValueError("El modo de procesamiento debe ser texto")
    modo_limpio = modo.strip().lower()
    if modo_limpio not in MODOS_PROCESAMIENTO:
        raise ValueError(f"Modo de procesamiento no valido: '{modo}'. Use 'planos' o 'anime'")
    return modo_limpio


def validar_perfil_anime(perfil):
    """Valida que el perfil anime pertenezca a los perfiles soportados."""
    if not isinstance(perfil, str):
        raise ValueError("El perfil anime debe ser texto")
    perfil_limpio = perfil.strip().lower()
    if perfil_limpio not in PERFILES_ANIME:
        raise ValueError(f"Perfil anime no valido: '{perfil}'")
    return perfil_limpio


def validar_seed(seed):
    """Valida la semilla opcional (-1 aleatorio o entero entre 0 y 2^32 - 1)."""
    if seed is None or seed == "":
        return -1
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("La semilla debe ser un numero entero")
    if seed < -1 or seed > SEED_MAXIMO:
        raise ValueError("La semilla esta fuera del rango permitido")
    return seed


def _validar_rango_numerico(valor, minimo, maximo, etiqueta):
    """Valida que un parametro numerico este dentro del rango aceptado por el Space."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"{etiqueta} debe ser un numero")
    if not minimo <= valor <= maximo:
        raise ValueError(f"{etiqueta} fuera de rango ({minimo} - {maximo})")
    return valor


def validar_steps(steps):
    """Valida el numero de pasos de inferencia (10 - 50)."""
    valor = _validar_rango_numerico(steps, STEPS_MINIMO, STEPS_MAXIMO, "El numero de pasos")
    return int(valor)


def validar_strength(strength):
    """Valida la fuerza de img2img (0.10 - 1.00)."""
    return float(
        _validar_rango_numerico(strength, STRENGTH_MINIMO, STRENGTH_MAXIMO, "El strength")
    )


def validar_guidance_scale(guidance_scale):
    """Valida el guidance scale (1.00 - 15.00)."""
    return float(
        _validar_rango_numerico(
            guidance_scale,
            GUIDANCE_SCALE_MINIMO,
            GUIDANCE_SCALE_MAXIMO,
            "El guidance scale",
        )
    )


def validar_controlnet_scale(controlnet_scale):
    """Valida la escala de ControlNet (0.00 - 1.50)."""
    return float(
        _validar_rango_numerico(
            controlnet_scale,
            CONTROLNET_SCALE_MINIMO,
            CONTROLNET_SCALE_MAXIMO,
            "La escala de ControlNet",
        )
    )


def validar_archivo_imagen(nombre_archivo, contenido):
    """Reutiliza validar_extension y validar_tamano_archivo sobre un archivo cargado."""
    validar_extension(nombre_archivo)
    if not isinstance(contenido, (bytes, bytearray)):
        raise ValueError("El contenido del archivo debe ser binario")
    validar_tamano_archivo(len(contenido))
    return nombre_archivo
