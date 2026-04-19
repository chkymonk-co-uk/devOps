#!/usr/bin/env python3
import sys
sys.path.append('/home/mikey/.openclaw/workspace/projects/trading/exchange')

import yaml
import os

print("Testing alert bot initialization...")
config_path = os.path.join(os.path.dirname(__file__), "rules.yaml")
print(f"Config path: {config_path}")
print(f"File exists: {os.path.exists(config_path)}")

with open(config_path, 'r') as f:
    config = yaml.safe_load(f)
    
print(f"Symbol: {config.get('symbol')}")
print(f"Alerts: {len(config.get('alerts', []))}")

# Test imports
from blofin_client import BlofinClient, load_credentials
from paper_trader import PaperTrader

print("\nTesting credentials...")
creds = load_credentials()
print(f"API_KEY exists: {bool(creds.get('API_KEY'))}")

print("\nTesting client...")
client = BlofinClient(
    api_key=creds.get("API_KEY"),
    api_secret=creds.get("API_SECRET"),
    passphrase=creds.get("PASSPHRASE"),
    subaccount_uid=creds.get("SUBACCOUNT_UID"),
    use_demo=False
)

print("\nTesting balance...")
balance = client.get_balance()
print(f"Balance response code: {balance.get('code')}")

print("\nTesting PaperTrader...")
trader = PaperTrader(client, initial_balance=10000.0)
print(f"Trader created, balance: {trader.get_balance()}")

print("\n✅ All tests passed!")