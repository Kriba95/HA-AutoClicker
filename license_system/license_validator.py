"""
License Validator for HA-AutoClicker
Used in the application to validate license keys
"""

import hashlib
import hmac
import base64
import json
from datetime import datetime

class LicenseValidator:
    def __init__(self):
        """Initialize the license validator with the same secret key"""
        # This must match the secret key used in key_generator.py
        self.secret_key = b'HA-AutoClicker-2026-Master-Secret-Key-v1'

    def validate_key(self, license_key):
        """
        Validate a license key
        Args:
            license_key: The license key to validate
        Returns:
            dict with validation result: {'valid': bool, 'data': dict, 'message': str}
        """
        try:
            # Remove formatting dashes and whitespace
            clean_key = license_key.replace('-', '').replace(' ', '').strip()

            if not clean_key:
                return {'valid': False, 'data': None, 'message': 'Empty license key'}

            # Decode from base64
            combined = base64.b64decode(clean_key)

            # Split data and signature
            parts = combined.split(b'::')
            if len(parts) != 2:
                return {'valid': False, 'data': None, 'message': 'Invalid key format'}

            key_bytes, provided_signature = parts

            # Verify signature
            expected_signature = hmac.new(self.secret_key, key_bytes, hashlib.sha256).digest()

            if not hmac.compare_digest(expected_signature, provided_signature):
                return {'valid': False, 'data': None, 'message': 'Invalid license key'}

            # Parse key data
            key_data = json.loads(key_bytes.decode())

            # Check expiry if present
            if 'expiry' in key_data:
                expiry_date = datetime.fromisoformat(key_data['expiry'])
                if datetime.now() > expiry_date:
                    return {
                        'valid': False,
                        'data': key_data,
                        'message': f"License expired on {expiry_date.strftime('%Y-%m-%d')}"
                    }

            return {
                'valid': True,
                'data': key_data,
                'message': 'License activated successfully!'
            }

        except Exception as e:
            return {'valid': False, 'data': None, 'message': 'Invalid license key'}

    def is_activated(self, config):
        """
        Check if the application is activated
        Args:
            config: Configuration dict containing license_key
        Returns:
            bool: True if activated, False otherwise
        """
        if 'license_key' not in config or not config['license_key']:
            return False

        result = self.validate_key(config['license_key'])
        return result['valid']
