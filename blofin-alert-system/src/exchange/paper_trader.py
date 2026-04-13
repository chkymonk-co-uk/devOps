#!/usr/bin/env python3
"""
Paper Trading Simulator for Blofin
Simulates trades without executing real orders. Tracks virtual balance and positions.
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from blofin_client import BlofinClient, load_credentials

class PaperTrader:
    """Simulates trading without real money"""
    
    def __init__(self, client, initial_balance=10000.0):
        self.client = client
        self.balance = initial_balance  # Virtual USDT
        self.positions = {}  # symbol -> {side, size, entry_price}
        self.orders = []  # Order history
        self.trades = []  # Trade history
        
    def get_balance(self):
        return self.balance
    
    def get_position(self, symbol):
        return self.positions.get(symbol)
    
    def place_buy_order(self, symbol, size, price=None, order_type="limit"):
        """
        Simulate a buy order
        
        Args:
            symbol: Trading pair (e.g., "BTC-USDT")
            size: Order size in contracts
            price: Price for limit orders (None for market)
            order_type: "limit" or "market"
        """
        # Get current price if market order
        if order_type == "market" or price is None:
            ticker = self.client.get_ticker(symbol)
            if ticker.get("code") == "0":
                price = float(ticker["data"].get("last", 0))
            else:
                return {"error": "Could not fetch price", "ticker": ticker}
        
        cost = size * price
        
        # Check if we have enough balance
        if cost > self.balance:
            return {
                "error": "Insufficient balance",
                "required": cost,
                "available": self.balance
            }
        
        # Execute the trade (simulation)
        self.balance -= cost
        
        # Update or create position
        if symbol in self.positions:
            pos = self.positions[symbol]
            # Average into position
            total_size = pos["size"] + size
            avg_price = ((pos["size"] * pos["entry_price"]) + (size * price)) / total_size
            pos["size"] = total_size
            pos["entry_price"] = avg_price
        else:
            self.positions[symbol] = {
                "side": "buy",
                "size": size,
                "entry_price": price
            }
        
        # Record the trade
        trade = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "symbol": symbol,
            "side": "buy",
            "size": size,
            "price": price,
            "cost": cost,
            "balance_after": self.balance
        }
        self.trades.append(trade)
        self.orders.append(trade)
        
        return {
            "success": True,
            "order": trade,
            "position": self.positions[symbol],
            "balance": self.balance
        }
    
    def place_sell_order(self, symbol, size, price=None, order_type="limit"):
        """
        Simulate a sell order (closes or reduces long position)
        """
        # Check if we have a position
        if symbol not in self.positions:
            return {"error": "No open position", "symbol": symbol}
        
        pos = self.positions[symbol]
        if pos["side"] != "buy":
            return {"error": "Position is not long", "symbol": symbol}
        
        if size > pos["size"]:
            return {
                "error": "Size exceeds position",
                "position_size": pos["size"],
                "requested": size
            }
        
        # Get current price if market order
        if order_type == "market" or price is None:
            ticker = self.client.get_ticker(symbol)
            if ticker.get("code") == "0":
                price = float(ticker["data"].get("last", 0))
            else:
                return {"error": "Could not fetch price", "ticker": ticker}
        
        # Calculate PnL
        revenue = size * price
        cost_basis = size * pos["entry_price"]
        pnl = revenue - cost_basis
        
        # Update balance
        self.balance += revenue
        
        # Update or close position
        pos["size"] -= size
        if pos["size"] <= 0:
            del self.positions[symbol]
        
        # Record the trade
        trade = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "symbol": symbol,
            "side": "sell",
            "size": size,
            "price": price,
            "revenue": revenue,
            "pnl": pnl,
            "balance_after": self.balance
        }
        self.trades.append(trade)
        self.orders.append(trade)
        
        return {
            "success": True,
            "order": trade,
            "position": self.positions.get(symbol),
            "balance": self.balance,
            "pnl": pnl
        }
    def get_portfolio_summary(self):
        """Get current portfolio status"""
        total_value = self.balance
        
        # Add unrealized PnL from open positions
        unrealized_pnl = 0
        for symbol, pos in self.positions.items():
            ticker = self.client.get_ticker(symbol)
            if ticker.get("code") == "0":
                current_price = float(ticker["data"].get("last", 0))
                market_value = pos["size"] * current_price
                cost_basis = pos["size"] * pos["entry_price"]
                
                unrealized_pnl += (market_value - cost_basis)
                # FIX: Add the full market value of the position to the remaining cash balance
                total_value += market_value
                
        return {
            "balance": self.balance,
            "unrealized_pnl": unrealized_pnl,
            "total_value": total_value,
            "open_positions": len(self.positions),
            "positions": self.positions,
            "total_trades": len(self.trades)
        }    

    def save_state(self, filepath="paper_trader_state.json"):
        """Save trader state to file"""
        state = {
            "balance": self.balance,
            "positions": self.positions,
            "trades": self.trades,
            "saved_at": datetime.now(timezone.utc).isoformat()
        }
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2)
        return filepath
    
    def load_state(self, filepath="paper_trader_state.json"):
        """Load trader state from file"""
        try:
            with open(filepath, 'r') as f:
                state = json.load(f)
            self.balance = state.get("balance", 10000.0)
            self.positions = state.get("positions", {})
            self.trades = state.get("trades", [])
            return True
        except FileNotFoundError:
            return False


def run_paper_trading_demo():
    """Run a demo paper trading session"""
    print("=" * 60)
    print("BLOFIN PAPER TRADING DEMO")
    print("=" * 60)
    
    # Initialize client and paper trader
    creds = load_credentials()
    client = BlofinClient(
        api_key=creds.get("API_KEY"),
        api_secret=creds.get("API_SECRET"),
        passphrase=creds.get("PASSPHRASE"),
        subaccount_uid=creds.get("SUBACCOUNT_UID"),
        use_demo=False
    )
    
    trader = PaperTrader(client, initial_balance=10000.0)  # Start with $10k virtual
    
    print(f"\nStarting Balance: ${trader.get_balance():,.2f} USDT")
    
    # Get current BTC price
    print("\nFetching BTC-USDT price...")
    ticker = client.get_ticker("BTC-USDT")
    if ticker.get("code") == "0":
        current_price = float(ticker["data"].get("last", 0))
        print(f"Current BTC Price: ${current_price:,.2f}")
    else:
        print(f"Error fetching price: {ticker}")
        return
    
    # Simulate a buy order
    print("\n" + "-" * 60)
    print("SIMULATED TRADE 1: Buy 0.1 BTC-USDT")
    print("-" * 60)
    result = trader.place_buy_order("BTC-USDT", 0.1, order_type="market")
    if result.get("success"):
        print(f"✓ Order filled at ${result['order']['price']:,.2f}")
        print(f"  Cost: ${result['order']['cost']:,.2f}")
        print(f"  Balance: ${result['balance']:,.2f}")
        print(f"  Position: {result['position']['size']} BTC @ ${result['position']['entry_price']:,.2f}")
    else:
        print(f"✗ Order failed: {result.get('error')}")
    
    # Get portfolio summary
    print("\n" + "-" * 60)
    print("PORTFOLIO SUMMARY")
    print("-" * 60)
    summary = trader.get_portfolio_summary()
    print(f"Balance: ${summary['balance']:,.2f}")
    print(f"Unrealized PnL: ${summary['unrealized_pnl']:,.2f}")
    print(f"Total Value: ${summary['total_value']:,.2f}")
    print(f"Open Positions: {summary['open_positions']}")
    
    # Simulate a sell order
    print("\n" + "-" * 60)
    print("SIMULATED TRADE 2: Sell 0.05 BTC-USDT")
    print("-" * 60)
    result = trader.place_sell_order("BTC-USDT", 0.05, order_type="market")
    if result.get("success"):
        print(f"✓ Order filled at ${result['order']['price']:,.2f}")
        print(f"  Revenue: ${result['order']['revenue']:,.2f}")
        print(f"  PnL: ${result['pnl']:,.2f}")
        print(f"  Balance: ${result['balance']:,.2f}")
        if result['position']:
            print(f"  Remaining Position: {result['position']['size']} BTC")
        else:
            print(f"  Position: Closed")
    else:
        print(f"✗ Order failed: {result.get('error')}")
    
    # Final summary
    print("\n" + "=" * 60)
    print("FINAL PORTFOLIO SUMMARY")
    print("=" * 60)
    summary = trader.get_portfolio_summary()
    print(f"Balance: ${summary['balance']:,.2f}")
    print(f"Unrealized PnL: ${summary['unrealized_pnl']:,.2f}")
    print(f"Total Value: ${summary['total_value']:,.2f}")
    print(f"Total Trades: {summary['total_trades']}")
    
    # Save state
    state_file = trader.save_state()
    print(f"\nState saved to: {state_file}")
    print("=" * 60)


if __name__ == "__main__":
    run_paper_trading_demo()
