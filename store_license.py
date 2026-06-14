"""
store_license.py
Microsoft Store License + In-App Purchase integration
for HANARO JUDGE DOJANG

Store ID:  9PJGQV55377D
PFN:       HANARO.HANAROJUDGEDOJANG_nwb0r6bnzmnae
MSA App:   8cb3ce21-3e47-42c3-9eda-ebcea7531955

IAP Product IDs (set these in Partner Center):
  hanaro_professional_1yr   → Professional $149/yr  (15 judges)
  hanaro_premium_1yr        → Premium      $299/yr  (100 judges)

This module:
1. Checks current Store subscription status (WinRT API)
2. Falls back to license.key file (for serial/gift keys)
3. Returns a unified LICENSE dict used by server.py
"""

import os
import sys
import json
import time
import logging

log = logging.getLogger('hanaro.store')

# ── IAP Product IDs (must match Partner Center exactly) ──
PRODUCT_PROFESSIONAL = 'hanaro_professional_1yr'
PRODUCT_PREMIUM      = 'hanaro_premium_1yr'

PLAN_MAP = {
    PRODUCT_PROFESSIONAL: {'tier': 'professional', 'judge_limit': 15,  'label': 'Professional'},
    PRODUCT_PREMIUM:      {'tier': 'premium',       'judge_limit': 100, 'label': 'Premium'},
}

FREE_LICENSE = {
    'tier':        'free',
    'company':     '',
    'status':      'free',
    'days_left':   0,
    'judge_limit': 2,
    'expiry':      '',
    'message':     '',
    'source':      'free',
}


# ══════════════════════════════════════════
#  WinRT Store API (Windows 10/11 only)
# ══════════════════════════════════════════

def _get_store_context():
    """
    Returns a Windows.Services.Store.StoreContext via WinRT.
    Requires: pip install winrt-Windows.Services.Store
    Only works inside an MSIX-packaged app.
    """
    try:
        from winrt.windows.services.store import StoreContext
        return StoreContext.get_default()
    except ImportError:
        log.debug('winrt not available — skipping Store check')
        return None
    except Exception as e:
        log.debug(f'StoreContext unavailable: {e}')
        return None


async def _check_store_subscriptions():
    """
    Query Microsoft Store for active subscriptions.
    Returns plan dict or None.
    """
    ctx = _get_store_context()
    if not ctx:
        return None

    try:
        import asyncio
        from winrt.windows.services.store import StoreContext

        # Get licenses for all add-ons
        product_ids = list(PLAN_MAP.keys())
        result = await asyncio.ensure_future(
            ctx.get_store_products_async(
                ['Durable'],
                product_ids
            )
        )
        if result.extended_error:
            log.warning(f'Store products query error: {result.extended_error}')
            return None

        for pid, plan in PLAN_MAP.items():
            product = result.products.lookup(pid)
            if product:
                lic = product.sku_store_ids
                # Check active subscription license
                for sku_id in product.skus:
                    sub_info = sku_id.subscription_info
                    if sub_info:
                        license_result = await asyncio.ensure_future(
                            ctx.get_app_and_optional_store_package_updates_async()
                        )
                # Simpler: just check if they've purchased it
                if product.is_in_user_collection:
                    log.info(f'Store subscription active: {pid}')
                    return plan

        return None

    except Exception as e:
        log.warning(f'Store subscription check failed: {e}')
        return None


def check_store_license():
    """
    Synchronous wrapper. Returns plan dict or None.
    Runs the async check in a new event loop.
    """
    try:
        import asyncio
        loop = asyncio.new_event_loop()
        result = loop.run_until_complete(_check_store_subscriptions())
        loop.close()
        return result
    except Exception as e:
        log.debug(f'Store license check error: {e}')
        return None


# ══════════════════════════════════════════
#  Serial Key fallback (gift / promo)
# ══════════════════════════════════════════

_LICENSE_SECRET = b'HANARO-JUDGE-2025-SECRET-KEY'

def _sign(payload: str, length: int = 10) -> str:
    import hmac, hashlib
    return hmac.new(_LICENSE_SECRET, payload.encode(),
                    hashlib.sha256).hexdigest()[:length].upper()


def check_serial_key(base_dir: str):
    """
    Reads license.key from base_dir.
    Format:
      Line 1: XXXXX-XXXXX-XXXXX-XXXXX-XXXXX
      Line 2: Company Name
    Returns plan dict with company, expiry, etc. or None.
    """
    key_file = os.path.join(base_dir, 'license.key')
    if not os.path.exists(key_file):
        return None
    try:
        lines   = open(key_file, encoding='utf-8').read().strip().splitlines()
        key     = lines[0].strip().upper().replace(' ', '')
        company = lines[1].strip() if len(lines) > 1 else ''
        parts   = key.split('-')
        if len(parts) != 5:
            return {'invalid': True}
        raw = ''.join(parts)
        if len(raw) != 25:
            return {'invalid': True}
        tier_code       = parts[0][:2]
        expiry_encoded  = parts[1] + parts[2]
        sig             = parts[3] + parts[4]
        payload         = f'{tier_code}-{expiry_encoded}'
        if sig != _sign(payload, 10):
            return {'invalid': True}
        expiry_int = int(expiry_encoded, 36)
        expiry_str = str(expiry_int)
        from datetime import date
        expiry = date(int(expiry_str[:4]), int(expiry_str[4:6]), int(expiry_str[6:8]))
        tier_map = {'PR': 'professional', 'PM': 'premium'}
        tier = tier_map.get(tier_code)
        if not tier:
            return {'invalid': True}
        from datetime import date as _date
        days = (expiry - _date.today()).days
        if days < 0:
            return {'expired': True, 'expiry': expiry.isoformat()}
        plan = dict(PLAN_MAP.get(
            PRODUCT_PROFESSIONAL if tier == 'professional' else PRODUCT_PREMIUM
        ))
        plan.update({
            'company':   company,
            'expiry':    expiry.isoformat(),
            'days_left': days,
            'status':    'warning' if days <= 14 else 'ok',
            'message':   f'Expires in {days} days' if days <= 14 else '',
            'source':    'serial_key',
        })
        return plan
    except Exception as e:
        log.debug(f'Serial key parse error: {e}')
        return {'invalid': True}


# ══════════════════════════════════════════
#  Main resolver
# ══════════════════════════════════════════

def resolve_license(base_dir: str) -> dict:
    """
    Priority:
      1. Microsoft Store active subscription
      2. Serial key file (gift/promo)
      3. Free plan
    Returns unified LICENSE dict compatible with server.py
    """

    # ── 1. Check Store subscription ──
    store_plan = check_store_license()
    if store_plan:
        return {
            'tier':        store_plan['tier'],
            'company':     '',           # Store doesn't provide company name
            'status':      'ok',
            'days_left':   365,          # subscription renews automatically
            'judge_limit': store_plan['judge_limit'],
            'expiry':      '',           # managed by Store
            'message':     '',
            'source':      'store',
        }

    # ── 2. Check serial key ──
    serial = check_serial_key(base_dir)
    if serial and not serial.get('invalid') and not serial.get('expired'):
        plan = PLAN_MAP.get(
            PRODUCT_PROFESSIONAL if serial['tier'] == 'professional'
            else PRODUCT_PREMIUM
        )
        return {
            'tier':        serial['tier'],
            'company':     serial.get('company', ''),
            'status':      serial.get('status', 'ok'),
            'days_left':   serial.get('days_left', 0),
            'judge_limit': plan['judge_limit'],
            'expiry':      serial.get('expiry', ''),
            'message':     serial.get('message', ''),
            'source':      'serial_key',
        }

    # ── 3. Free plan ──
    return dict(FREE_LICENSE)


# ══════════════════════════════════════════
#  Purchase flow (called from launcher UI)
# ══════════════════════════════════════════

async def _purchase_async(product_id: str):
    """Trigger Store purchase UI for given product."""
    ctx = _get_store_context()
    if not ctx:
        return {'ok': False, 'error': 'Store not available'}
    try:
        result = await ctx.request_purchase_async(product_id)
        from winrt.windows.services.store import StorePurchaseStatus
        if result.status == StorePurchaseStatus.SUCCEEDED:
            return {'ok': True}
        elif result.status == StorePurchaseStatus.ALREADY_PURCHASED:
            return {'ok': True, 'already': True}
        else:
            return {'ok': False, 'status': str(result.status)}
    except Exception as e:
        return {'ok': False, 'error': str(e)}


def purchase(product_id: str) -> dict:
    """Synchronous purchase trigger."""
    import asyncio
    loop = asyncio.new_event_loop()
    result = loop.run_until_complete(_purchase_async(product_id))
    loop.close()
    return result


def purchase_professional() -> dict:
    return purchase(PRODUCT_PROFESSIONAL)


def purchase_premium() -> dict:
    return purchase(PRODUCT_PREMIUM)
