import unittest

from security import (
    generate_key_pair,
    serialize_public_key,
    sign_message,
    verify_signature
)


class TestSecurity(unittest.TestCase):

    def setUp(self):
        self.private_key, self.public_key = generate_key_pair()
        self.public_key_hex = serialize_public_key(self.public_key)

        self.message = {
            "task_id": "task-001",
            "sender_id": "client-001",
            "task_name": "add_numbers",
            "arguments": [10, 20],
            "timestamp": 1796500000,
            "nonce": "unique-nonce-001"
        }

    def test_valid_signature(self):
        signature = sign_message(self.message, self.private_key)
        signed_message = {**self.message, "signature": signature}

        self.assertTrue(
            verify_signature(signed_message, self.public_key_hex)
        )

    def test_modified_message_rejected(self):
        signature = sign_message(self.message, self.private_key)
        signed_message = {**self.message, "signature": signature}

        signed_message["arguments"] = [100, 200]

        self.assertFalse(
            verify_signature(signed_message, self.public_key_hex)
        )

    def test_wrong_public_key_rejected(self):
        signature = sign_message(self.message, self.private_key)
        signed_message = {**self.message, "signature": signature}

        _, wrong_public_key = generate_key_pair()
        wrong_public_key_hex = serialize_public_key(wrong_public_key)

        self.assertFalse(
            verify_signature(signed_message, wrong_public_key_hex)
        )

    def test_missing_signature_rejected(self):
        self.assertFalse(
            verify_signature(self.message, self.public_key_hex)
        )

    def test_invalid_signature_rejected(self):
        signed_message = {
            **self.message,
            "signature": "invalid-signature"
        }

        self.assertFalse(
            verify_signature(signed_message, self.public_key_hex)
        )


if __name__ == "__main__":
    unittest.main()
