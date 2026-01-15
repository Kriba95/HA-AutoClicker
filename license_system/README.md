# HA-AutoClicker License System

This directory contains the license key generation and validation system for HA-AutoClicker.

## Files

- `key_generator.py` - Generate license keys (use this to create keys)
- `license_validator.py` - Validate license keys (used by the application)
- `__init__.py` - Package initialization

## Generating License Keys

### Generate Lifetime Keys
```bash
python key_generator.py generate 10 lifetime
```

### Generate Time-Limited Keys (e.g., 30 days)
```bash
python key_generator.py generate 5 30
```

### Generate One-Year Keys
```bash
python key_generator.py generate 10 365
```

## Validating a License Key

```bash
python key_generator.py validate YOUR-LICENSE-KEY-HERE
```

## Example Keys

Here are some pre-generated test keys that work:

1. eyJnZ-W5lcm-F0ZWQ-iOiAi-MjAyN-i0wMS-0xNFQ-xODoz-MDoxO-C4yND-E1MjE-iLCAi-aWQiO-iAiVV-NFUi0-wMDAx-IiwgI-nR5cG-UiOiA-ibGlm-ZXRpb-WUifT-o6nuO-e0rQq-iCS62-0wYM9-ajmUP-zoifu-bzIYC-O2sWD-ZGRh0-=

2. eyJnZ-W5lcm-F0ZWQ-iOiAi-MjAyN-i0wMS-0xNFQ-xODoz-MDoxO-C4yND-Q2MTc-iLCAi-aWQiO-iAiVV-NFUi0-wMDAy-IiwgI-nR5cG-UiOiA-ibGlm-ZXRpb-WUifT-o6vhR-wlfwy-/4mGF-Vd+cb-63bvH-p5Frv-F+bAl-0/eF5-GHSTo-=

3. eyJnZ-W5lcm-F0ZWQ-iOiAi-MjAyN-i0wMS-0xNFQ-xODoz-MDoxO-C4yND-Q2NzI-iLCAi-aWQiO-iAiVV-NFUi0-wMDAz-IiwgI-nR5cG-UiOiA-ibGlm-ZXRpb-WUifT-o6F8W-bQ4AJ-IISpT-bBdHu-a6pxz-0gwoR-FIMAi-MEmG1-k+Pcc-=

## Security Notes

- The secret key in `key_generator.py` and `license_validator.py` must match
- Keep the secret key private and secure
- In production, use environment variables or a secure key vault
- License keys are signed using HMAC-SHA256

## How It Works

1. Each license key contains:
   - User ID
   - Generation timestamp
   - License type (lifetime or expiry date)
   - HMAC signature for validation

2. The key is:
   - JSON serialized
   - HMAC-SHA256 signed
   - Base64 encoded
   - Formatted with dashes for readability

3. Validation verifies:
   - Key format is correct
   - Signature is valid
   - Key hasn't expired (if time-limited)
