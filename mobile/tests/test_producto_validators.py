import unittest

from validators import validate_producto


class ProductoValidatorsTest(unittest.TestCase):
    def setUp(self):
        self.values = {
            "nombre": "  Jabón (cachorros)  ", "marca": "Café & Cía.",
            "precio": "12.10", "stock": "7", "categoria_id": "4",
        }

    def test_required_fields_and_optional_initial_stock(self):
        _, errors = validate_producto({}, {4})
        self.assertEqual(set(errors), {"nombre", "marca", "precio", "categoria_id"})
        payload, errors = validate_producto({**self.values, "stock": " "}, {4})
        self.assertNotIn("stock", payload)
        self.assertFalse(errors)
        _, errors = validate_producto({**self.values, "stock": ""}, {4}, editar=True)
        self.assertIn("stock", errors)

    def test_valid_punctuation_unicode_and_text_lengths(self):
        payload, errors = validate_producto(self.values, {4})
        self.assertEqual(payload["nombre"], "Jabón (cachorros)")
        self.assertEqual(payload["marca"], "Café & Cía.")
        self.assertFalse(errors)
        _, errors = validate_producto({**self.values, "nombre": "ñ" * 150, "marca": "á" * 100}, {4})
        self.assertFalse(errors)
        _, errors = validate_producto({**self.values, "nombre": "ñ" * 151, "marca": "á" * 101}, {4})
        self.assertEqual(set(errors), {"nombre", "marca"})

    def test_decimal_boundaries_and_strict_format(self):
        for value, expected in (("0", "0.00"), (".1", "0.10"), ("+2.", "2.00"), ("9999999999.99", "9999999999.99")):
            with self.subTest(value=value):
                payload, errors = validate_producto({**self.values, "precio": value}, {4})
                self.assertEqual(payload["precio"], expected)
                self.assertFalse(errors)
        for value in ("-0.01", "10000000000", "0.001", "1,25", "1e2", "Sí", "NaN"):
            with self.subTest(value=value):
                _, errors = validate_producto({**self.values, "precio": value}, {4})
                self.assertIn("precio", errors)

    def test_stock_is_sent_as_json_integer_with_exact_bounds(self):
        for value, expected in (("0", 0), ("0007", 7), ("4294967295", 4294967295)):
            with self.subTest(value=value):
                payload, errors = validate_producto({**self.values, "stock": value}, {4})
                self.assertIs(type(payload["stock"]), int)
                self.assertEqual(payload["stock"], expected)
                self.assertFalse(errors)
        for value in ("-1", "1.0", "2e3", "4294967296", "9" * 50):
            with self.subTest(value=value):
                _, errors = validate_producto({**self.values, "stock": value}, {4})
                self.assertIn("stock", errors)

    def test_category_must_exist_and_is_serialized_as_integer(self):
        payload, _ = validate_producto(self.values, {4})
        self.assertIs(type(payload["categoria_id"]), int)
        for ids in (set(), {8}):
            _, errors = validate_producto(self.values, ids)
            self.assertIn("categoria_id", errors)
