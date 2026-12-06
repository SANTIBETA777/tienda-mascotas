import unittest

from validators import validate_categoria


class CategoriaValidatorsTest(unittest.TestCase):
    def test_requires_name_and_type_and_allows_blank_description(self):
        data, errors = validate_categoria({})
        self.assertEqual(set(errors), {"nombre", "tipo_mascota"})
        self.assertIsNone(data["descripcion"])
        data, errors = validate_categoria({"nombre": " Aves ", "tipo_mascota": "  Loro ", "descripcion": " "})
        self.assertEqual(data, {"nombre": "Aves", "tipo_mascota": "Loro", "descripcion": None})
        self.assertEqual(errors, {})

    def test_accepts_legitimate_punctuation_case_and_line_breaks(self):
        data, errors = validate_categoria({
            "nombre": "Higiene & cuidado (cachorros)",
            "tipo_mascota": "Gato europeo",
            "descripcion": "Ración A.\nRación B.",
        })
        self.assertEqual(data["descripcion"], "Ración A.\nRación B.")
        self.assertEqual(data["nombre"], "Higiene & cuidado (cachorros)")
        self.assertEqual(errors, {})

    def test_limits_name_and_type_by_characters(self):
        for extra, expected in ((0, set()), (1, {"nombre", "tipo_mascota"})):
            with self.subTest(extra=extra):
                _, errors = validate_categoria({"nombre": "ñ" * (150 + extra), "tipo_mascota": "a" * (100 + extra)})
                self.assertEqual(set(errors), expected)

    def test_limits_nullable_description_by_utf8_bytes(self):
        text = "🐾" * 16383 + "abc"
        data, errors = validate_categoria({"nombre": "Prueba", "tipo_mascota": "Perro", "descripcion": text})
        self.assertEqual(errors, {})
        self.assertEqual(len(data["descripcion"].encode()), 65535)
        _, errors = validate_categoria({"nombre": "Prueba", "tipo_mascota": "Perro", "descripcion": text + "d"})
        self.assertEqual(set(errors), {"descripcion"})
