"""Cliente de integracion con Hugging Face Spaces mediante gradio_client.

Space: ``per58t/proteo-anime-api`` (Gradio, ZeroGPU, publico).
Endpoint: ``/generar_anime`` con ocho parametros:

    1. input_img        (archivo de imagen via handle_file)
    2. prompt           (str)
    3. negative_prompt  (str)
    4. strength         (float, 0.75)
    5. controlnet_scale (float, 0.65)
    6. guidance_scale   (float, 7.0)
    7. steps            (int, 35)
    8. seed             (int, 42; -1 = aleatoria)
"""

import os
import shutil
import tempfile

from src.proteo.anime.config import load_hf_space_config


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class HuggingFaceClientError(Exception):
    """Error base en la comunicacion con el servicio remoto de Hugging Face."""


class HuggingFaceConfigError(HuggingFaceClientError):
    """Error por ausencia o invalidez de configuracion del Space."""


class HuggingFaceConnectionError(HuggingFaceClientError):
    """Error de red, timeout o indisponibilidad del Space remoto."""


class HuggingFaceResponseError(HuggingFaceClientError):
    """La respuesta devuelta por el Space remoto no contiene una imagen valida."""


def _redact_secret(text, secret):
    """Evita que el token de Hugging Face aparezca en mensajes de error o logs."""
    if secret and secret in text:
        return text.replace(secret, "***")
    return text


def _extraer_ruta_resultado(resultado):
    """Extrae una ruta local, URL o diccionario de archivo desde la respuesta Gradio."""
    if isinstance(resultado, (list, tuple)) and resultado:
        return _extraer_ruta_resultado(resultado[0])
    if isinstance(resultado, dict):
        if resultado.get("path"):
            return resultado["path"]
        if resultado.get("url"):
            return resultado["url"]
    ruta_objeto = getattr(resultado, "path", None)
    if isinstance(ruta_objeto, str) and ruta_objeto.strip():
        return ruta_objeto.strip()
    if isinstance(resultado, str) and resultado.strip():
        return resultado.strip()
    return None


def _es_png_valido(ruta):
    """Verifica existencia, tamano y firma binaria PNG de un archivo."""
    if not ruta or not os.path.isfile(ruta):
        return False
    if os.path.getsize(ruta) <= len(PNG_SIGNATURE):
        return False
    with open(ruta, "rb") as archivo:
        return archivo.read(len(PNG_SIGNATURE)) == PNG_SIGNATURE


def _es_error_de_timeout(exc):
    """Detecta timeouts de httpx, de la libreria estandar o del mensaje remoto."""
    if isinstance(exc, TimeoutError):
        return True
    try:
        import httpx
    except ImportError:  # pragma: no cover - httpx es dependencia de gradio_client
        httpx = None
    if httpx is not None and isinstance(exc, httpx.TimeoutException):
        return True
    mensaje = str(exc).lower()
    return "timeout" in mensaje or "timed out" in mensaje


def _es_error_del_space(exc):
    """Detecta errores funcionales devueltos por el Space (gradio_client.AppError)."""
    return any(base.__name__ == "AppError" for base in type(exc).__mro__)


class HuggingFaceAnimeClient:
    """Cliente Gradio para ejecutar transformacion anime en Hugging Face ZeroGPU."""

    def __init__(self, space_config=None, client_factory=None, file_handler=None):
        self.config = space_config or load_hf_space_config()
        self._client_factory = client_factory
        self._file_handler = file_handler

    def _validar_configuracion(self):
        if not self.config.space_id:
            raise HuggingFaceConfigError(
                "HF_SPACE_ID no esta configurado en el entorno."
            )

    def _crear_cliente(self):
        if self._client_factory is not None:
            return self._client_factory(self.config)
        try:
            from gradio_client import Client
        except ImportError as exc:
            raise HuggingFaceConfigError(
                "gradio_client no esta instalado en el entorno."
            ) from exc

        try:
            return Client(
                self.config.space_id,
                token=self.config.hf_token or None,
                httpx_kwargs={"timeout": self.config.timeout_seconds},
                verbose=False,
            )
        except TypeError as exc:
            raise HuggingFaceConfigError(
                "La version instalada de gradio_client no soporta los parametros "
                "requeridos; actualice a gradio_client>=2.7.0."
            ) from exc

    def _preparar_archivo(self, image_path):
        if self._file_handler is not None:
            return self._file_handler(image_path)
        try:
            from gradio_client import handle_file
        except ImportError as exc:
            raise HuggingFaceConfigError(
                "gradio_client no esta instalado en el entorno."
            ) from exc
        return handle_file(image_path)

    def _descargar_resultado_remoto(self, url):
        """Descarga por HTTP una URL de salida cuando Gradio no entrego ruta local."""
        try:
            import httpx
        except ImportError:  # pragma: no cover - httpx es dependencia de gradio_client
            return None
        try:
            with httpx.Client(
                timeout=self.config.timeout_seconds,
                follow_redirects=True,
            ) as http:
                respuesta = http.get(url)
                respuesta.raise_for_status()
                contenido = respuesta.content
        except Exception:
            return None
        if not contenido:
            return None
        descriptor, ruta_temporal = tempfile.mkstemp(suffix=".png")
        with os.fdopen(descriptor, "wb") as archivo:
            archivo.write(contenido)
        return ruta_temporal

    def generate_anime_image(
        self,
        image_path,
        positive_prompt,
        negative_prompt,
        generation_config,
        output_path,
    ):
        """Envia imagen, prompts y parametros al Space y guarda el PNG resultante."""
        self._validar_configuracion()

        parametros = generation_config.parametros_api(
            input_img=None,
            prompt=positive_prompt,
            negative_prompt=negative_prompt,
        )

        try:
            client = self._crear_cliente()
            parametros["input_img"] = self._preparar_archivo(image_path)
            resultado = client.predict(
                **parametros,
                api_name=self.config.api_name,
            )
        except HuggingFaceClientError:
            raise
        except Exception as exc:
            mensaje = _redact_secret(str(exc), self.config.hf_token)
            if _es_error_de_timeout(exc):
                raise HuggingFaceConnectionError(
                    "Tiempo de espera agotado al conectar con el Space remoto."
                ) from exc
            if _es_error_del_space(exc):
                raise HuggingFaceResponseError(
                    f"El Space remoto devolvio un error: {mensaje}"
                ) from exc
            raise HuggingFaceConnectionError(
                f"Error al comunicarse con Hugging Face Space: {mensaje}"
            ) from exc

        ruta_remota = _extraer_ruta_resultado(resultado)
        descarga_temporal = None
        try:
            if ruta_remota and not os.path.isfile(ruta_remota):
                descarga_temporal = self._descargar_resultado_remoto(ruta_remota)
                if descarga_temporal:
                    ruta_remota = descarga_temporal

            if not _es_png_valido(ruta_remota):
                raise HuggingFaceResponseError(
                    "El Space remoto no devolvio un archivo PNG valido."
                )

            destino_dir = os.path.dirname(os.path.abspath(output_path))
            os.makedirs(destino_dir, exist_ok=True)
            shutil.copyfile(ruta_remota, output_path)

            if not _es_png_valido(output_path):
                if os.path.exists(output_path):
                    os.remove(output_path)
                raise HuggingFaceResponseError(
                    "La imagen copiada al almacenamiento local no es un PNG valido."
                )
            return output_path
        except OSError as exc:
            raise HuggingFaceResponseError(
                "No se pudo guardar el resultado del Space en el almacenamiento local."
            ) from exc
        finally:
            if descarga_temporal and os.path.exists(descarga_temporal):
                os.remove(descarga_temporal)
