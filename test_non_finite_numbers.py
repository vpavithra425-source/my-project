import unittest

from security import (
    generate_key_pair,
    serialize_public_key,
    canonical_message,
    calculate_payload_digest,
    verify_signature
)


class TestNonFiniteNumbers(unittest.TestCase):

    def setUp(self):
        _, public_key = generate_key_pair()
        self.public_key_hex = serialize_public_key(public_key)

    def test_canonical_message_rejects_non_finite_numbers(self):
        values = [
            float("nan"),
            float("inf"),
            float("-inf")
        ]

        for value in values:
            with self.subTest(value=value):
                message = {"arguments": [value, 20]}

                with self.assertRaises(ValueError):
                    canonical_message(message)

    def test_payload_digest_rejects_non_finite_numbers(self):
        values = [
            float("nan"),
            float("inf"),
            float("-inf")
        ]

        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    calculate_payload_digest([value, 20])

    def test_signature_verification_rejects_non_finite_numbers(self):
        values = [
            float("nan"),
            float("inf"),
            float("-inf")
        ]

        for value in values:
            with self.subTest(value=value):
                message = {
                    "arguments": [value, 20],
                    "signature": "00" * 64
                }

                self.assertFalse(
                    verify_signature(message, self.public_key_hex)
                )


if __name__ == "__main__":
    unittest.main()