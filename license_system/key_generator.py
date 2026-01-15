"""
License Key Generator for HA-AutoClicker
Generates and validates license keys using cryptographic signatures
"""

import hashlib
import hmac
import base64
import secrets
import json
from datetime import datetime, timedelta

class LicenseKeyGenerator:
    def __init__(self, secret_key=None):
        """
        Initialize the license key generator
        Args:
            secret_key: Secret key for HMAC signing (keep this private!)
        """
        if secret_key is None:
            # This is your master secret - KEEP THIS PRIVATE!
            # In production, store this securely (env variable, key vault, etc.)
            self.secret_key = b'HA-AutoClicker-2026-Master-Secret-Key-v1'
        else:
            self.secret_key = secret_key.encode() if isinstance(secret_key, str) else secret_key

    def generate_key(self, user_id=None, expiry_days=None):
        """
        Generate a license key
        Args:
            user_id: Optional user identifier
            expiry_days: Number of days until expiration (None = lifetime)
        Returns:
            License key string
        """
        # Generate random key data
        key_data = {
            'id': user_id or secrets.token_hex(8),
            'generated': datetime.now().isoformat(),
            'type': 'lifetime' if expiry_days is None else f'{expiry_days}days'
        }

        if expiry_days is not None:
            expiry = datetime.now() + timedelta(days=expiry_days)
            key_data['expiry'] = expiry.isoformat()

        # Serialize key data
        key_json = json.dumps(key_data, sort_keys=True)
        key_bytes = key_json.encode()

        # Create HMAC signature
        signature = hmac.new(self.secret_key, key_bytes, hashlib.sha256).digest()

        # Combine data and signature
        combined = key_bytes + b'::' + signature

        # Encode to base64 for readability
        license_key = base64.b64encode(combined).decode()

        # Format as XXXXX-XXXXX-XXXXX-XXXXX for better readability
        formatted_key = '-'.join([license_key[i:i+5] for i in range(0, len(license_key), 5)])

        return formatted_key

    def validate_key(self, license_key):
        """
        Validate a license key
        Args:
            license_key: The license key to validate
        Returns:
            dict with validation result: {'valid': bool, 'data': dict, 'message': str}
        """
        try:
            # Remove formatting dashes
            clean_key = license_key.replace('-', '').strip()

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
                return {'valid': False, 'data': None, 'message': 'Invalid signature'}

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
                'message': 'License is valid'
            }

        except Exception as e:
            return {'valid': False, 'data': None, 'message': f'Validation error: {str(e)}'}


def generate_keys(count=10, key_type='lifetime'):
    """
    Generate multiple license keys for distribution
    Args:
        count: Number of keys to generate
        key_type: 'lifetime' or number of days (e.g., 30, 365)
    """
    generator = LicenseKeyGenerator()

    expiry_days = None if key_type == 'lifetime' else int(key_type)

    print(f"\n{'='*60}")
    print(f"Generating {count} {key_type} license keys")
    print(f"{'='*60}\n")

    keys = []
    for i in range(count):
        key = generator.generate_key(
            user_id=f"USER-{i+1:04d}",
            expiry_days=expiry_days
        )
        keys.append(key)
        print(f"Key #{i+1}: {key}")

    # Save to file
    filename = f"license_keys_{key_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    with open(filename, 'w') as f:
        f.write(f"HA-AutoClicker License Keys ({key_type})\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"{'='*60}\n\n")
        for i, key in enumerate(keys, 1):
            f.write(f"Key #{i}: {key}\n")

    print(f"\n{'='*60}")
    print(f"Keys saved to: {filename}")
    print(f"{'='*60}\n")


if __name__ == '__main__':
    import sys

    # Example usage
    generator = LicenseKeyGenerator()

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == 'generate':
            count = int(sys.argv[2]) if len(sys.argv) > 2 else 10
            key_type = sys.argv[3] if len(sys.argv) > 3 else 'lifetime'
            generate_keys(count, key_type)

        elif command == 'validate':
            if len(sys.argv) > 2:
                test_key = sys.argv[2]
                result = generator.validate_key(test_key)
                print(f"\nValidation Result:")
                print(f"Valid: {result['valid']}")
                print(f"Message: {result['message']}")
                if result['data']:
                    print(f"Data: {json.dumps(result['data'], indent=2)}")
            else:
                print("Usage: python key_generator.py validate <LICENSE_KEY>")

    else:
        print("HA-AutoClicker License Key Generator")
        print("\nUsage:")
        print("  Generate keys: python key_generator.py generate [count] [type]")
        print("    Example: python key_generator.py generate 10 lifetime")
        print("    Example: python key_generator.py generate 5 365")
        print("\n  Validate key: python key_generator.py validate <LICENSE_KEY>")
        print("\nGenerating 5 sample keys...\n")
        generate_keys(5, 'lifetime')
