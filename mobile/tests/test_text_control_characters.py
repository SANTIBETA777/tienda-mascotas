import unittest

from validators import validate_categoria, validate_login, validate_movimiento, validate_producto


class TextControlCharactersTest(unittest.TestCase):
    def test_rejects_invisible_control_characters_in_single_line_fields(self):
        _, product_errors = validate_producto(
            {"nombre": "Correa\x00", "marca": "\x1fMarca", "precio": "15", "categoria_id": "1"}, {1},
        )
        _, category_errors = validate_categoria({"nombre": "Perros", "tipo_mascota": "Perro\nGato"})
        self.assertEqual(set(product_errors), {"nombre", "marca"})
        self.assertEqual(set(category_errors), {"tipo_mascota"})
        self.assertIn("email", validate_login("a\x00@example.invalid", "clave"))

    def test_allows_legitimate_unicode_and_multiline_text_but_rejects_control_bytes(self):
        description = "Colección Ñ 🐾\nTalla S/M\tDisponible"
        data, errors = validate_categoria({"nombre": "Collares · edición Ñ", "tipo_mascota": "Perro", "descripcion": description})
        self.assertEqual(errors, {})
        self.assertEqual(data["descripcion"], description)
        _, errors = validate_categoria({"nombre": "Perro", "tipo_mascota": "Perro", "descripcion": "Texto\x1b"})
        self.assertEqual(set(errors), {"descripcion"})
        base = {"producto_id": "1", "tipo": "entrada", "cantidad": "2"}
        data, errors = validate_movimiento({**base, "motivo": "Reposición \n Bodega 2"}, {1})
        self.assertEqual(errors, {})
        self.assertEqual(data["motivo"], "Reposición \n Bodega 2")
        _, errors = validate_movimiento({**base, "motivo": "Conteo\x7f"}, {1})
        self.assertEqual(set(errors), {"motivo"})
