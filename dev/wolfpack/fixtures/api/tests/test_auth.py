import unittest

from app import auth, db


class AuthTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()

    def test_signup_then_login(self):
        auth.signup(self.conn, "a@example.com", "s3cret")
        self.assertIsNotNone(auth.login(self.conn, "a@example.com", "s3cret"))

    def test_wrong_password(self):
        auth.signup(self.conn, "b@example.com", "s3cret")
        self.assertIsNone(auth.login(self.conn, "b@example.com", "nope"))

    def test_duplicate_email(self):
        auth.signup(self.conn, "c@example.com", "x")
        with self.assertRaises(ValueError):
            auth.signup(self.conn, "c@example.com", "y")


if __name__ == "__main__":
    unittest.main()
