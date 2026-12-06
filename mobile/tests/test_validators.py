import unittest

from validators import validate_login


class LoginValidationTest(unittest.TestCase):
    def test_rejects_missing_fields(self):
        self.assertEqual(set(validate_login("   ", "")), {"email", "password"})

    def test_validates_email_format_and_length(self):
        for email in ("sin-arroba", "a@@example.invalid", "a b@example.invalid", "a" * 192 + "@b"):
            with self.subTest(email=email):
                self.assertIn("email", validate_login(email, "x"))
        self.assertEqual(validate_login(" persona+local@example.invalid ", "x"), {})

    def test_password_uses_utf8_bytes_and_rejects_null(self):
        self.assertEqual(validate_login("demo@example.invalid", "ñ" * 36), {})
        for password in ("ñ" * 37, "x\x00y", "x" * 73):
            with self.subTest(password=password):
                self.assertIn("password", validate_login("demo@example.invalid", password))

    def test_spaces_in_password_are_not_trimmed(self):
        self.assertIn("password", validate_login("demo@example.invalid", " "))
        self.assertEqual(validate_login("demo@example.invalid", " x "), {})
