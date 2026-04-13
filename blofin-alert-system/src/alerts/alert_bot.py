#!/usr/bin/env python3
"""
Custom Alert Bot - FREE alternative to TradingView
Evaluates user-defined rules every 30 seconds and triggers trades.
"""

import sys
import os
sys.path.append('/home/mikey/.openclaw/workspace/projects/trading/exchange')

import yaml
import pandas as pd
import numpy as np
import time
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from blofin_client import BlofinClient, load_credentials
from paper_trader import PaperTrader

class AlertBot:
    """Evaluates custom alert rules and triggers trades."""
    
    def __init__(self, config_path: str):
        self.config_path = config_path
        self.config = self.load_config()
        self.symbol = self.config.get('symbol', 'BTC-USDT')
        self.check_interval = self.config.get('check_interval_seconds', 30)
        
        # Load credentials and setup client
        creds = load_credentials()
        self.client = BlofinClient(
            api_key=creds.get("API_KEY"),
            api_secret=creds.get("API_SECRET"),
            passphrase=creds.get("PASSPHRASE"),
            subaccount_uid=creds.get("SUBACCOUNT_UID"),
            use_demo=False
        )
        
        # Initialize paper trader with correct state
        state_path = self.get_state_path()
        self.trader = PaperTrader(self.client, initial_balance=10000.0)
        if os.path.exists(state_path):
            loaded = self.trader.load_state(state_path)
            if loaded:
                print(f"✓ Loaded existing paper trading state from {state_path}")
                print(f"  Balance: ${self.trader.get_balance():.2f}")
                position = self.trader.get_position(self.symbol)
                if position:
                    print(f"  Position: {position['size']} {self.symbol} @ ${position['entry_price']:.2f}")
            else:
                print(f"✗ Failed to load state from {state_path}, using fresh balance")
        else:
            print(f"⚠️ State file not found at {state_path}, starting fresh")
        
        self.alerts = self.config.get('alerts', [])
        self.risk_rules = self.config.get('risk_management', {})
        
        # Market data cache
        self.market_data = {}
        self.indicators = {}
        
    def get_state_path(self) -> str:
        """Get absolute path to paper trader state file."""
        return os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "paper_trader_state.json"
        )
        
    def load_config(self) -> Dict:
        """Load YAML configuration file."""
        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def fetch_market_data(self, interval: str = "1m", limit: int = 50) -> pd.DataFrame:
        """Fetch OHLCV data and calculate indicators."""
        response = self.client.get_candles(self.symbol, interval, limit)
        if response.get("code") != "0":
            raise Exception(f"Error fetching candles: {response}")
        
        candles = response.get("data", [])
        if len(candles) > 0 and len(candles[0]) == 8:
            columns = ["timestamp", "open", "high", "low", "close", "volume", "amount", "count"]
        else:
            columns = ["timestamp", "open", "high", "low", "close", "volume", "amount", "count", "unknown"][:len(candles[0])] if candles else []
            
        df = pd.DataFrame(candles, columns=columns)
        df["timestamp"] = pd.to_datetime(df["timestamp"].astype(float) / 1000, unit="s")
        df["close"] = df["close"].astype(float)
        
        # Calculate indicators
        self.calculate_indicators(df)
        return df
    
    def calculate_indicators(self, df: pd.DataFrame):
        """Calculate technical indicators for condition evaluation."""
        close = df['close']
        
        # RSI
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        self.indicators['rsi'] = rsi.iloc[-1] if not rsi.empty else 50
        
        # Moving averages
        self.indicators['sma_5'] = close.rolling(window=5).mean().iloc[-1] if len(close) >= 5 else close.iloc[-1]
        self.indicators['sma_10'] = close.rolling(window=10).mean().iloc[-1] if len(close) >= 10 else close.iloc[-1]
        self.indicators['sma_20'] = close.rolling(window=20).mean().iloc[-1] if len(close) >= 20 else close.iloc[-1]
        self.indicators['sma_50'] = close.rolling(window=50).mean().iloc[-1] if len(close) >= 50 else close.iloc[-1]
        
        # Bollinger Bands
        sma_20 = close.rolling(window=20).mean()
        std_20 = close.rolling(window=20).std()
        self.indicators['bb_upper'] = (sma_20 + (std_20 * 2)).iloc[-1] if len(close) >= 20 else close.iloc[-1]
        self.indicators['bb_lower'] = (sma_20 - (std_20 * 2)).iloc[-1] if len(close) >= 20 else close.iloc[-1]
        self.indicators['bb_middle'] = sma_20.iloc[-1] if len(close) >= 20 else close.iloc[-1]
        
        # MACD (simplified)
        exp1 = close.ewm(span=12, adjust=False).mean()
        exp2 = close.ewm(span=26, adjust=False).mean()
        macd = exp1 - exp2
        signal = macd.ewm(span=9, adjust=False).mean()
        self.indicators['macd'] = macd.iloc[-1] if not macd.empty else 0
        self.indicators['macd_signal'] = signal.iloc[-1] if not signal.empty else 0
        
        # Current price
        self.indicators['price'] = close.iloc[-1]
        self.indicators['close'] = close.iloc[-1]
        
        # Volume
        self.indicators['volume'] = df['volume'].iloc[-1] if 'volume' in df.columns else 0
    
    def evaluate_condition(self, condition: str) -> bool:
        """Safely evaluate a condition string using current indicators."""
        # Replace indicator names with their values
        eval_str = condition.lower()
        
        # Map indicator names to values
        indicator_map = {
            'price': self.indicators['price'],
            'close': self.indicators['close'],
            'rsi(14)': self.indicators['rsi'],
            'rsi': self.indicators['rsi'],
            'macd': self.indicators['macd'],
            'signal': self.indicators['macd_signal'],
            'bb_upper': self.indicators['bb_upper'],
            'bb_lower': self.indicators['bb_lower'],
            'volume': self.indicators['volume'],
            'sma_5': self.indicators['sma_5'],
            'sma_10': self.indicators['sma_10'],
            'sma_20': self.indicators['sma_20'],
            'sma_50': self.indicators['sma_50']
        }
        
        # Replace indicator names with their numeric values
        for key, value in indicator_map.items():
            eval_str = eval_str.replace(key, str(value))
        
        # Safely evaluate the expression
        try:
            # Use eval with limited builtins for safety
            result = eval(eval_str, {"__builtins__": {}}, {})
            return bool(result)
        except Exception as e:
            print(f"Error evaluating condition '{condition}': {e}")
            return False
    
    def check_risk_rules(self, action: str = None) -> bool:
        """Check risk management rules before trading."""
        position = self.trader.get_position(self.symbol)
        
        # Max open positions check (only for buys)
        if action != 'sell' and len(self.trader.positions) >= self.risk_rules.get('max_open_positions', 10):
            print(f"Risk rule: Max open positions reached ({self.risk_rules.get('max_open_positions', 10)})")
            return False
            
        # Max position size check (only for buys)
        if action != 'sell' and position and position['size'] >= self.risk_rules.get('max_position_size_btc', 0.1):
            print(f"Risk rule: Max position size reached ({self.risk_rules.get('max_position_size_btc', 0.1)} BTC)")
            return False
            
        return True
    
    def execute_alert(self, alert: Dict):
        """Execute a triggered alert."""
        action = alert['action'].lower()
        size = alert['size']
        
        if not self.check_risk_rules(action):
            print(f"Risk rules blocked execution of alerts: {alert['name']}")
            return
            
        action = alert['action'].lower()
        size = alert['size']
        
        print(f"Executing alert: {alert['name']} - {action.upper()} {size} {self.symbol}")
        
        if action == 'buy':
            result = self.trader.place_buy_order(self.symbol, size, order_type="market")
        elif action == 'sell':
            result = self.trader.place_sell_order(self.symbol, size, order_type="market")
        else:
            print(f"Unknown action: {action}")
            return
            
        if result.get("success"):
            print(f"✓ Trade successful! {result.get('message', '')}")
            saved_path = self.trader.save_state(self.get_state_path())
            print(f"  State saved to: {saved_path}")
        else:
            print(f"✗ Trade failed: {result.get('error', 'Unknown error')}")
    
    def run_check(self):
        """Run a single check of all alerts."""
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        print(f"\n=== Alert Check @ {now_str} ===")
        
        # Fetch latest market data
        try:
            df = self.fetch_market_data("1m", 50)
        except Exception as e:
            print(f"Error fetching market data: {e}")
            return
            
        print(f"Current price: ${self.indicators['price']:.2f}")
        print(f"RSI(14): {self.indicators['rsi']:.2f}")
        print(f"MACD: {self.indicators['macd']:.4f}, Signal: {self.indicators['macd_signal']:.4f}")
        
        # Evaluate each enabled alert
        triggered = 0
        for alert in self.alerts:
            if not alert.get('enabled', True):
                continue
                
            condition = alert.get('condition', '')
            if not condition:
                continue
                
            if self.evaluate_condition(condition):
                print(f"✅ Alert triggered: {alert['name']} - {condition}")
                self.execute_alert(alert)
                triggered += 1
        
        print(f"Total alerts triggered: {triggered}")
        print(f"Current balance: ${self.trader.get_balance():.2f}")
    
    def run(self):
        """Main loop - run checks continuously."""
        print("=" * 60)
        print("CUSTOM ALERT BOT - FREE TradingView Alternative")
        print("=" * 60)
        print(f"Symbol: {self.symbol}")
        print(f"Check interval: {self.check_interval} seconds")
        print(f"Loaded {len([a for a in self.alerts if a.get('enabled', True)])} enabled alerts")
        print("=" * 60)
        
        iteration = 1
        try:
            while True:
                self.run_check()
                print(f"\nSleeping for {self.check_interval} seconds...")
                time.sleep(self.check_interval)
                iteration += 1
        except KeyboardInterrupt:
            print("\n\nAlert bot stopped by user.")
            print(f"Final balance: ${self.trader.get_balance():.2f}")
        except Exception as e:
            print(f"\nError in alert bot: {e}")
            import traceback
            traceback.print_exc()

def main():
    config_path = os.path.join(os.path.dirname(__file__), "rules.yaml")
    bot = AlertBot(config_path)
    bot.run()

if __name__ == "__main__":
    main()