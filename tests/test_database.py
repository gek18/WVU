import os
import unittest
from unittest.mock import patch

from app import create_app, database_url


class DatabaseConfigTests(unittest.TestCase):
    @patch.dict(os.environ, DATABASE_URL="sqlite://")
    def test_reject_non_postgresql(self):
        with self.assertRaisesRegex(ValueError, "Only PostgreSQL"):
            create_app()

    @patch.dict(os.environ, DATABASE_URL="postgresql://localhost/shared_test",
                TEST_DATABASE_URL="postgresql://localhost/shared_test")
    def test_reject_shared_database(self):
        with self.assertRaisesRegex(ValueError, "separate PostgreSQL"):
            database_url(testing=True)
