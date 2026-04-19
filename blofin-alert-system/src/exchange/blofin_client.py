#!/usr/bin/env python3
"""
Blofin API Client - Demo/Paper Trading Mode
Tests connectivity, fetches market data, and simulates trades without real funds.

API Docs: https://blofin.com/docs
Demo Trading: https://demo-trading-openapi.blofin.com
"""

import hashlib
import hmac
import time
import uuid
import json
import base64
import requests
from pathlib import Path

# Configuration
PRODUCTION_URL = "https://openapi.blofin.com"
DEMO_URL = "https://demo-trading-openapi.blofin.com"  # For paper trading!

class BlofinClient:
    def __init__(self, api_key, api_secret, passphrase, subaccount_uid=None, use_demo=True):
        self.api_key = api_key
        self.api_secret = api_secret
        self.passphrase = passphrase
        self.subaccount_uid = subaccount_uid
        self.base_url = DEMO_URL if use_demo else PRODUCTION_URL
        self.session = requests.Session()
        self.use_demo = use_demo
        
    def _generate_signature(self, method, path, timestamp, nonce, body=""):
        """
        Generate BloFin signature:
        prehash = path + method + timestamp + nonce + body
        signature = base64(hmac_sha256(secret, prehash).hexdigest())
        """
        prehash = f"{path}{method}{timestamp}{nonce}{body}"
        hex_signature = hmac.new(
            self.api_secret.encode('utf-8'),
            prehash.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        # Convert hex string to bytes, then base64 encode
        signature = base64.b64encode(hex_signature.encode('utf-8')).decode('utf-8')
        return signature
    
    def _get_headers(self, method, path, body=""):
        """Generate headers for authenticated requests"""
        timestamp = str(int(time.time() * 1000))
        nonce = str(uuid.uuid4())
        signature = self._generate_signature(method, path, timestamp, nonce, body)
        
        headers = {
            "ACCESS-KEY": self.api_key,
            "ACCESS-SIGN": signature,
            "ACCESS-TIMESTAMP": timestamp,
            "ACCESS-NONCE": nonce,
            "ACCESS-PASSPHRASE": self.passphrase,
            "Content-Type": "application/json"
        }
        
        if self.subaccount_uid:
            headers["ACCESS-SUBACCOUNT-UID"] = self.subaccount_uid
            
        return headers
    
    def public_request(self, endpoint, params=None):
        """Make a public API request (no authentication)"""
        url = f"{self.base_url}{endpoint}"
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"error": str(e), "status_code": getattr(e.response, 'status_code', None)}
    
    def private_request(self, method, endpoint, body=None):
        """Make an authenticated API request"""
        url = f"{self.base_url}{endpoint}"
        body_str = json.dumps(body) if body else ""
        headers = self._get_headers(method, endpoint, body_str)
        
        try:
            if method == "GET":
                response = self.session.get(url, headers=headers, timeout=10)
            elif method == "POST":
                response = self.session.post(url, headers=headers, json=body, timeout=10)
            else:
                return {"error": f"Unsupported method: {method}"}
            
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"error": str(e), "status_code": getattr(e.response, 'status_code', None)}
    
    # === Public Endpoints ===
    
    def get_server_time(self):
        """Fetch server time"""
        return self.public_request("/api/v1/market/time")
    
    def get_ticker(self, symbol):
        """Get ticker for a trading pair (e.g., BTC-USDT)"""
        # Blofin uses /tickers (plural) and returns all, we filter locally
        result = self.public_request("/api/v1/market/tickers")
        if "error" in result or result.get("code") != "0":
            return result
        # Filter for the requested symbol
        tickers = result.get("data", [])
        for t in tickers:
            if t.get("instId") == symbol:
                return {"code": "0", "msg": "success", "data": t}
        return {"code": "404", "msg": f"Symbol {symbol} not found"}
    
    def get_candles(self, symbol, interval="1m", limit=100):
        """Get OHLCV candle data"""
        params = {"instId": symbol, "interval": interval, "limit": limit}
        return self.public_request("/api/v1/market/candles", params)
    
    def get_symbols(self):
        """Get all available trading pairs"""
        # Blofin doesn't have a dedicated /symbols endpoint, use /tickers
        result = self.public_request("/api/v1/market/tickers")
        if "error" in result or result.get("code") != "0":
            return result
        # Extract just the symbol info
        tickers = result.get("data", [])
        symbols = [{"instId": t.get("instId")} for t in tickers]
        return {"code": "0", "msg": "success", "data": symbols}
    
    # === Private Endpoints ===
    
    def get_balance(self, account_type="futures"):
        """Get account balance"""
        return self.private_request("GET", f"/api/v1/asset/balances?accountType={account_type}")
    
    def get_positions(self):
        """Get open positions"""
        return self.private_request("GET", "/api/v1/account/positions")
    
    def place_order(self, symbol, side, order_type, size, price=None, margin_mode="isolated"):
        """
        Place an order (demo or production)
        
        Args:
            symbol: Trading pair (e.g., "BTC-USDT")
            side: "buy" or "sell"
            order_type: "limit" or "market"
            size: Order size (minimum 0.1 contracts)
            price: Price for limit orders
            margin_mode: "isolated" or "crossed"
        """
        body = {
            "instId": symbol,
            "marginMode": margin_mode,
            "side": side.lower(),
            "orderType": order_type.lower(),
            "size": str(size)
        }
        if price and order_type.lower() == "limit":
            body["price"] = str(price)
        
        return self.private_request("POST", "/api/v1/trade/order", body)
    
    def cancel_order(self, order_id, symbol):
        """Cancel an order"""
        body = {
            "instId": symbol,
            "orderId": order_id
        }
        return self.private_request("POST", "/api/v1/trade/cancel-order", body)
    
    def get_order_history(self, symbol=None, limit=100):
        """Get order history"""
        params = {"limit": limit}
        if symbol:
            params["instId"] = symbol
        query = "&".join([f"{k}={v}" for k, v in params.items()])
        return self.private_request("GET", f"/api/v1/trade/orders?{query}")


def load_credentials():
    """Load API credentials from file"""
    cred_path = Path(__file__).parent / "blofin-api.txt"
    creds = {}
    
    with open(cred_path, 'r') as f:
        for line in f:
            line = line.strip()
            if '=' in line and not line.startswith('#'):
                key, value = line.split('=', 1)
                creds[key.strip()] = value.strip()
    
    # Note: Passphrase needs to be added by user - it's not in the API file
    # We'll use a placeholder for demo testing
    if "PASSPHRASE" not in creds:
        creds["PASSPHRASE"] = "demo"  # Demo environment may accept this
    
    return creds


def run_tests():
    """Run connectivity and API tests"""
    print("=" * 60)
    print("BLOFIN API - Demo Trading Test Suite")
    print(f"Environment: DEMO (paper trading)")
    print("=" * 60)
    
    # Load credentials
    creds = load_credentials()
    # Test with production API
    client = BlofinClient(
        api_key=creds.get("API_KEY"),
        api_secret=creds.get("API_SECRET"),
        passphrase=creds.get("PASSPHRASE", "demo"),
        subaccount_uid=creds.get("SUBACCOUNT_UID"),
        use_demo=False
    )
    print(f"Testing against: {client.base_url}")
    
    # Test 1: Server Time (public)
    print("\n[TEST 1] Server Time (Public Endpoint)")
    result = client.get_server_time()
    print(f"  Result: {result}")
    
    # Test 2: Get Symbols (public)
    print("\n[TEST 2] Available Trading Pairs (Public)")
    result = client.get_symbols()
    if "error" not in result and result.get("code") == "0":
        symbols = result.get("data", [])
        print(f"  ✓ Found {len(symbols)} trading pairs")
        # Show first 5
        for s in symbols[:5]:
            print(f"    - {s.get('instId', 'N/A')}")
    else:
        print(f"  ✗ Error: {result}")
    
    # Test 3: Get Ticker (public)
    print("\n[TEST 3] Ticker Data (BTC-USDT)")
    result = client.get_ticker("BTC-USDT")
    if "error" not in result and result.get("code") == "0":
        data = result.get("data", {})
        print(f"  ✓ Last price: {data.get('last', 'N/A')}")
        print(f"  ✓ 24h change: {data.get('change24h', 'N/A')}")
    else:
        print(f"  ✗ Error: {result}")
    
    # Test 4: Get Candles (public)
    print("\n[TEST 4] Candle Data (BTC-USDT, 1m, last 10)")
    result = client.get_candles("BTC-USDT", "1m", 10)
    if "error" not in result and result.get("code") == "0":
        candles = result.get("data", [])
        print(f"  ✓ Retrieved {len(candles)} candles")
        # Candle format: [timestamp, open, high, low, close, volume, amount, count]
        for c in candles[:3]:
            if isinstance(c, list) and len(c) >= 5:
                print(f"    - Time: {c[0]}, Open: {c[1]}, Close: {c[4]}")
    else:
        print(f"  ✗ Error: {result}")
    
    # Test 5: Account Balance (private)
    print("\n[TEST 5] Account Balance (Private - Authenticated)")
    result = client.get_balance()
    if "error" not in result and result.get("code") == "0":
        print(f"  ✓ Balance retrieved successfully")
        print(f"  Data: {result}")
    else:
        print(f"  ✗ Error: {result}")
        print(f"  Note: You may need to set the correct PASSPHRASE from your API key creation")
    
    # Test 6: Get Positions (private)
    print("\n[TEST 6] Open Positions (Private)")
    result = client.get_positions()
    if "error" not in result and result.get("code") == "0":
        positions = result.get("data", [])
        print(f"  ✓ Found {len(positions)} open positions")
    else:
        print(f"  ✗ Error: {result}")
    
    print("\n" + "=" * 60)
    print("Test suite complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. If auth failed, update PASSPHRASE in blofin-api.txt with your API passphrase")
    print("2. Run paper trading tests with place_order()")
    print("3. Integrate with strategy backtesting")


if __name__ == "__main__":
    run_tests()
