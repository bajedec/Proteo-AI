import unittest

from src.validadores import (
    validar_archivo_imagen,
    validar_extension,
    validar_grosor_linea,
    validar_modo_procesamiento,
    validar_perfil_anime,
    validar_prompt,
    validar_seed,
    validar_tamano_archivo,
    validar_tolerancia_rdp,
    EXTENSIONES_PERMITIDAS,
)


class TestValidarPrompt(unittest.TestCase):
    def test_prompt_valido(self):
        self.assertEqual(validar_prompt("  un paisaje  "), "un paisaje")

    def test_prompt_no_texto(self):
        with self.assertRaises(ValueError):
            validar_prompt(123)

    def test_prompt_muy_corto(self):
        with self.assertRaises(ValueError):
            validar_prompt("a")

    def test_prompt_muy_largo(self):
        with self.assertRaises(ValueError):
            validar_prompt("x" * 1000)

    def test_espacios_no_cuentan_para_el_largo(self):
        """El largo se mide despues de quitar espacios sobrantes."""
        with self.assertRaisesRegex(ValueError, "demasiado corto"):
            validar_prompt("  ab  ")


class TestValidarExtension(unittest.TestCase):
    """Pruebas de validar_extension: solo se permiten .png, .jpg y .jpeg."""

    def test_extension_valida(self):
        """Una extension permitida (aunque este en mayusculas) se acepta."""
        self.assertEqual(validar_extension("foto.PNG"), "foto.PNG")

    def test_extension_jpeg_valida(self):
        """Tambien se aceptan .jpg y .jpeg."""
        self.assertEqual(validar_extension("foto.jpg"), "foto.jpg")
        self.assertEqual(validar_extension("foto.jpeg"), "foto.jpeg")

    def test_extensiones_no_permitidas(self):
        """PDF, texto, sin extension, vacio, doble extension y espacio final."""
        casos = ["documento.pdf", "notas.txt", "archivo", "", "foto.png.exe", "foto.png "]
        for nombre in casos:
            with self.subTest(nombre=nombre):
                with self.assertRaisesRegex(ValueError, "Extension de archivo no permitida"):
                    validar_extension(nombre)

    def test_solo_extension_sin_nombre_rechazada(self):
        """'.png' no tiene nombre de archivo: no es valido."""
        for extension in EXTENSIONES_PERMITIDAS:
            with self.subTest(extension=extension):
                with self.assertRaisesRegex(ValueError, "nombre antes de la extension"):
                    validar_extension(extension)

    def test_extension_no_texto(self):
        for valor in (12345, None):
            with self.subTest(valor=valor):
                with self.assertRaisesRegex(ValueError, "debe ser texto"):
                    validar_extension(valor)


class TestValidarTamanoArchivo(unittest.TestCase):
    """Pruebas de validar_tamano_archivo: peso maximo permitido 10 MB."""

    def test_tamano_valido(self):
        """Un archivo de 500 KB debe ser aceptado."""
        self.assertEqual(validar_tamano_archivo(1024 * 500), 1024 * 500)

    def test_tamano_limite_exacto(self):
        """El limite exacto de 10 MB es aceptado."""
        limite = 10 * 1024 * 1024
        self.assertEqual(validar_tamano_archivo(limite), limite)

    def test_tamano_excede_limite(self):
        """Un archivo mayor a 10 MB debe lanzar ValueError."""
        limite_excedido = (10 * 1024 * 1024) + 1
        with self.assertRaises(ValueError):
            validar_tamano_archivo(limite_excedido)

    def test_tamano_cero_o_negativo(self):
        """Un archivo vacio o con tamano negativo debe lanzar ValueError."""
        with self.assertRaises(ValueError):
            validar_tamano_archivo(0)
        with self.assertRaises(ValueError):
            validar_tamano_archivo(-100)

    def test_tamano_no_numerico(self):
        """Tipos de datos invalidos deben lanzar ValueError."""
        with self.assertRaises(ValueError):
            validar_tamano_archivo("10MB")
        with self.assertRaises(ValueError):
            validar_tamano_archivo(None)
        with self.assertRaises(ValueError):
            validar_tamano_archivo(True)

    def test_varios_tamanos_con_subtest(self):
        """Refactor: prueba parametrizada con subTest para validar multiples rangos."""
        casos = [
            (1024, True),
            (5 * 1024 * 1024, True),
            (10 * 1024 * 1024, True),
            (0, False),
            (-50, False),
            (11 * 1024 * 1024, False),
        ]
        for tamano, esperado_valido in casos:
            with self.subTest(tamano=tamano):
                if esperado_valido:
                    self.assertEqual(validar_tamano_archivo(tamano), tamano)
                else:
                    with self.assertRaises(ValueError):
                        validar_tamano_archivo(tamano)


class TestValidarToleranciaRdp(unittest.TestCase):
    """Ciclo TDD: la tolerancia RDP debe ser numerica y estar en rango."""

    def test_tolerancia_valida(self):
        self.assertEqual(validar_tolerancia_rdp(1.2), 1.2)

    def test_limites_exactos(self):
        self.assertEqual(validar_tolerancia_rdp(0.1), 0.1)
        self.assertEqual(validar_tolerancia_rdp(10), 10)

    def test_tolerancia_no_numerica(self):
        for valor in ("1.2", None, True):
            with self.assertRaises(ValueError):
                validar_tolerancia_rdp(valor)

    def test_tolerancia_fuera_de_rango(self):
        for valor in (0, 0.05, 50, -1):
            with self.assertRaises(ValueError):
                validar_tolerancia_rdp(valor)


class TestValidadoresIntegracion(unittest.TestCase):
    """Pruebas para validadores de modo, grosor, perfil anime, seed y archivo."""

    def test_grosor_linea_valido_e_invalido(self):
        self.assertEqual(validar_grosor_linea(1.5), 1.5)
        for invalido in (0, 0.1, 15.0, "1.5", True):
            with self.assertRaises(ValueError):
                validar_grosor_linea(invalido)

    def test_modo_procesamiento_valido_e_invalido(self):
        self.assertEqual(validar_modo_procesamiento("PLANOS"), "planos")
        self.assertEqual(validar_modo_procesamiento(" anime "), "anime")
        for invalido in ("3d", "", 123):
            with self.assertRaises(ValueError):
                validar_modo_procesamiento(invalido)

    def test_perfil_anime_valido_e_invalido(self):
        self.assertEqual(validar_perfil_anime("Portrait"), "portrait")
        self.assertEqual(validar_perfil_anime("general"), "general")
        for invalido in ("mecha", "", None):
            with self.assertRaises(ValueError):
                validar_perfil_anime(invalido)

    def test_seed_valido_e_invalido(self):
        self.assertEqual(validar_seed(None), -1)
        self.assertEqual(validar_seed(""), -1)
        self.assertEqual(validar_seed(42), 42)
        for invalido in (-2, 2**32, "42", True):
            with self.assertRaises(ValueError):
                validar_seed(invalido)

    def test_validar_archivo_imagen(self):
        self.assertEqual(validar_archivo_imagen("foto.png", b"123"), "foto.png")
        with self.assertRaises(ValueError):
            validar_archivo_imagen("foto.pdf", b"123")
        with self.assertRaises(ValueError):
            validar_archivo_imagen("foto.png", b"")
        with self.assertRaises(ValueError):
            validar_archivo_imagen("foto.png", "no-bytes")


if __name__ == "__main__":
    unittest.main()
