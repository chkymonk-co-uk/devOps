#!/usr/bin/env python3
import sys
sys.path.append('/home/mikey/.openclaw/workspace/projects/trading/exchange')

print("1. Testing imports...")
try:
    import yaml
    print("✓ PyYAML")
except Exception as e:
    print(f"✗ PyYAML: {e}")

try:
    import pandas as pd
    print("✓ pandas")
except Exception as e:
    print(f"✗ pandas: {e}")

try:
    import numpy as np
    print("✓ numpy")
except Exception as e:
    print(f"✗ numpy: {e}")

try:
    from blofin_client import BlofinClient, load_credentials
    print("✓ blofin_client")
except Exception as e:
    print(f"✗ blofin_client: {e}")

try:
    from paper_trader import PaperTrader
    print("✓ paper_trader")
except Exception as e:
    print(f"✗ paper_trader: {e}")

print("\n2. Testing config load...")
try:
    with open('rules.yaml', 'r') as f:
        config = yaml.safe_load(f)
    print(f"✓ Config loaded: {len(config.get('alerts', []))} alerts")
except Exception as e:
    print(f"✗ Config load: {e}")

print("\n3. Testing Blofin API...")
try:
    creds = load_credentials()
    print(f"✓ Credentials loaded: API_KEY exists: {bool(creds.get('API_KEY'))}")
    
    client = BlofinClient(
        api_key=creds.get("API_KEY"),
        api_secret=creds.get("API_SECRET"),
        passphrase=creds.get("PASSPHRASE"),
        subaccount_uid=creds.get("SUBACCOUNT_UID"),
        use_demo=False
    )
    
    # Quick balance check
    balance = client.get_balance()
    print(f"✓ Balance API response: {balance.get('code')}")
    
    # Quick candles check
    candles = client.get_candles("BTC-USDT", "1m", 5)
    print(f"✓ Candles API response: {candles.get('code')}, {len(candles.get('data', []))} candles")
    
except Exception as e:
    print(f"✗ Blofin API: {e}")
    import traceback
    traceback.print_exc()

print("\n4. Testing indicator calculation...")
try:
    import pandas as pd
    import numpy as np
    
    # Mock data
    data = {
        'close': [72000 + i*10 for i in range(50)],
        'volume': [1000 for _ in range(50)]
    }
    df = pd.DataFrame(data)
    
    # RSI calculation
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    print(f"✓ RSI calculated: {rsi.iloc[-1]:.2f}")
    
    # Moving averages
    sma_5 = df['close'].rolling(window=5).mean().iloc[-1]
    sma_10 = df['close'].rolling(window=10).mean().iloc[-1]
    print(f"✓ SMA_5: {sma_5:.2f}, SMA_10: {sma_10:.2f}")
    
except Exception as e:
    print(f"✗ Indicator calc: {e}")

print("\n✅ Debug complete - checking for issues...")