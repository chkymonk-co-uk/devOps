import sys
from pathlib import Path

exchange_dir = Path(__file__).resolve().parent / "exchange"
sys.path.append(str(exchange_dir))

from fastapi import FastAPI, Request, Response
import json
import uvicorn
from blofin_client import BlofinClient, load_credentials
from paper_trader import PaperTrader

app = FastAPI(title="Ava TradingView Webhook")

creds = load_credentials()
client = BlofinClient(
    api_key=creds.get("API_KEY"),
    api_secret=creds.get("API_SECRET"),
    passphrase=creds.get("PASSPHRASE"),
    subaccount_uid=creds.get("SUBACCOUNT_UID"),
    use_demo=False
)
trader = PaperTrader(client, initial_balance=10000.0)
state_file = str(Path(__file__).resolve().parent / "paper_trader_state.json")
trader.load_state(filepath=state_file)

WEBHOOK_PASSPHRASE = "chkymonk-secret-777"

@app.post("/webhook")
async def receive_webhook(request: Request):
    # Read the raw body and strip out trailing whitespace/newlines
    raw_body = await request.body()
    cleaned_body = raw_body.decode('utf-8').strip()
    
    try:
        payload = json.loads(cleaned_body)
    except json.JSONDecodeError:
        print(f"Failed to parse JSON: {cleaned_body}")
        return Response(content="Invalid JSON format", status_code=400, media_type="text/plain")
        
    if payload.get("passphrase") != WEBHOOK_PASSPHRASE:
        return Response(content="Unauthorized", status_code=401, media_type="text/plain")
    
    symbol = payload.get("symbol")
    size = payload.get("size")
    action = payload.get("action", "").lower()
    
    if action == "buy":
        result = trader.place_buy_order(symbol, size, order_type="market")
    elif action == "sell":
        result = trader.place_sell_order(symbol, size, order_type="market")
    else:
        return Response(content="Invalid action", status_code=400, media_type="text/plain")
    
    if result.get("success"):
        trader.save_state(filepath=state_file)
        return Response(content="OK", status_code=200, media_type="text/plain")
    else:
        print(f"Trade Error: {result.get('error')}")
        return Response(content="Trade Failed", status_code=400, media_type="text/plain")

@app.get("/")
def read_root():
    return Response(content="OK", status_code=200, media_type="text/plain")

@app.get("/task-completion")
def get_task_completion():
    """Serve TASK_COMPLETION.md as HTML"""
    import markdown
    from pathlib import Path
    
    # Path to TASK_COMPLETION.md in workspace root
    workspace_root = Path("/home/mikey/.openclaw/workspace")
    task_file = workspace_root / "TASK_COMPLETION.md"
    
    if not task_file.exists():
        return Response(
            content="TASK_COMPLETION.md not found",
            status_code=404,
            media_type="text/plain"
        )
    
    try:
        with open(task_file, "r", encoding="utf-8") as f:
            markdown_content = f.read()
        
        # Convert to HTML
        html_content = markdown.markdown(markdown_content)
        
        # Wrap in basic HTML template
        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Task Completion Dashboard</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
                max-width: 1200px; margin: 0 auto; padding: 20px; background: #f5f5f5; }}
        .container {{ background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 3px solid #4CAF50; padding-bottom: 10px; }}
        h2 {{ color: #555; margin-top: 25px; }}
        h3 {{ color: #777; }}
        ul {{ line-height: 1.6; }}
        li {{ margin-bottom: 8px; }}
        .status-ok {{ color: #4CAF50; font-weight: bold; }}
        .status-pending {{ color: #FF9800; font-weight: bold; }}
        .timestamp {{ color: #999; font-size: 0.9em; font-style: italic; }}
        .note {{ background: #fffde7; padding: 15px; border-left: 4px solid #FFC107; margin: 20px 0; }}
    </style>
</head>
<body>
    <div class="container">
        {html_content}
    </div>
</body>
</html>"""
        
        return Response(content=html, status_code=200, media_type="text/html")
    except Exception as e:
        return Response(
            content=f"Error reading task completion: {str(e)}",
            status_code=500,
            media_type="text/plain"
        )

@app.get("/task-page")
def get_task_page():
    """Serve TASK_PAGE.md as HTML"""
    import markdown
    from pathlib import Path
    
    # Path to TASK_PAGE.md in workspace root
    workspace_root = Path("/home/mikey/.openclaw/workspace")
    task_file = workspace_root / "TASK_PAGE.md"
    
    if not task_file.exists():
        return Response(
            content="TASK_PAGE.md not found",
            status_code=404,
            media_type="text/plain"
        )
    
    try:
        with open(task_file, "r", encoding="utf-8") as f:
            markdown_content = f.read()
        
        # Convert to HTML
        html_content = markdown.markdown(markdown_content)
        
        # Wrap in basic HTML template with different color theme
        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Active Tasks Dashboard</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
                max-width: 1200px; margin: 0 auto; padding: 20px; background: #f0f4f8; }}
        .container {{ background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 3px solid #2196F3; padding-bottom: 10px; }}
        h2 {{ color: #555; margin-top: 25px; }}
        h3 {{ color: #777; }}
        ul {{ line-height: 1.6; }}
        li {{ margin-bottom: 8px; }}
        .status-ok {{ color: #4CAF50; font-weight: bold; }}
        .status-pending {{ color: #FF9800; font-weight: bold; }}
        .status-running {{ color: #2196F3; font-weight: bold; }}
        .status-benched {{ color: #9E9E9E; font-weight: bold; }}
        .timestamp {{ color: #999; font-size: 0.9em; font-style: italic; }}
        .note {{ background: #e8f4fd; padding: 15px; border-left: 4px solid #2196F3; margin: 20px 0; }}
        .priority {{ background: #fff3e0; padding: 3px 8px; border-radius: 4px; font-size: 0.8em; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="container">
        {html_content}
    </div>
</body>
</html>"""
        
        return Response(content=html, status_code=200, media_type="text/html")
    except Exception as e:
        return Response(
            content=f"Error reading task page: {str(e)}",
            status_code=500,
            media_type="text/plain"
        )

@app.get("/bot-status")
def get_bot_status():
    """Return current bot status as JSON"""
    import json
    from datetime import datetime, timezone
    from pathlib import Path
    
    state_file = Path(__file__).resolve().parent / "paper_trader_state.json"
    if not state_file.exists():
        return {"error": "State file not found", "status": "offline"}
    
    try:
        with open(state_file, "r") as f:
            state = json.load(f)
        
        # Get recent trades (last 5)
        recent_trades = state.get("trades", [])[-5:] if state.get("trades") else []
        
        # Calculate some stats
        total_trades = len(state.get("trades", []))
        positions = state.get("positions", {})
        
        # Try to get current price from API
        current_price = None
        try:
            response = client.get_candles("BTC-USDT", "1m", 1)
            if response.get("code") == "0" and response.get("data"):
                current_price = float(response["data"][0][4])  # close price
        except Exception as e:
            print(f"Error fetching price: {e}")
        
        status = {
            "status": "online",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "balance": state.get("balance", 0),
            "positions": positions,
            "total_trades": total_trades,
            "recent_trades": recent_trades,
            "current_price": current_price,
            "paper_trading": True,
            "state_file": str(state_file),
            "saved_at": state.get("saved_at", "unknown")
        }
        return status
    except Exception as e:
        return {"error": str(e), "status": "error"}

@app.get("/bot-panel")
def get_bot_panel():
    """Return HTML panel with auto-refreshing bot status"""
    html = """<!DOCTYPE html>
<html>
<head>
    <title>Bot Status Panel</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
                margin: 0; padding: 20px; background: #1a1a1a; color: #fff; }
        .panel { background: #2d2d2d; border-radius: 10px; padding: 20px; margin-bottom: 20px; 
                box-shadow: 0 4px 6px rgba(0,0,0,0.3); }
        h1 { color: #4CAF50; margin-top: 0; }
        h2 { color: #2196F3; border-bottom: 2px solid #333; padding-bottom: 8px; }
        .metric { display: flex; justify-content: space-between; margin: 10px 0; padding: 10px; 
                background: #3a3a3a; border-radius: 5px; }
        .metric-label { font-weight: bold; }
        .metric-value { color: #4CAF50; font-weight: bold; }
        .trade { padding: 8px; margin: 5px 0; background: #333; border-radius: 4px; font-size: 0.9em; }
        .buy { border-left: 4px solid #4CAF50; }
        .sell { border-left: 4px solid #f44336; }
        .refresh { background: #2196F3; color: white; border: none; padding: 10px 15px; 
                border-radius: 5px; cursor: pointer; margin-top: 10px; }
        .refresh:hover { background: #1976D2; }
        .timestamp { color: #aaa; font-size: 0.8em; }
        .status-online { color: #4CAF50; }
        .status-offline { color: #f44336; }
    </style>
    <script>
        function refreshStatus() {
            fetch('/bot-status')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('status').innerHTML = data.status === 'online' 
                        ? '<span class="status-online">✅ ONLINE</span>' 
                        : `<span class="status-offline">❌ ${data.status.toUpperCase()}</span>`;
                    
                    document.getElementById('balance').textContent = '$' + data.balance.toFixed(2);
                    document.getElementById('positions').textContent = JSON.stringify(data.positions, null, 2);
                    document.getElementById('total-trades').textContent = data.total_trades;
                    document.getElementById('current-price').textContent = data.current_price 
                        ? '$' + data.current_price.toFixed(2) : 'Unknown';
                    
                    // Update recent trades
                    const tradesContainer = document.getElementById('recent-trades');
                    tradesContainer.innerHTML = '';
                    if (data.recent_trades && data.recent_trades.length > 0) {
                        data.recent_trades.slice().reverse().forEach(trade => {
                            const div = document.createElement('div');
                            div.className = `trade ${trade.side}`;
                            div.innerHTML = `
                                <strong>${trade.side.toUpperCase()}</strong> ${trade.size} BTC @ $${trade.price.toFixed(2)}<br>
                                <small>${new Date(trade.timestamp).toLocaleTimeString()}</small>
                            `;
                            tradesContainer.appendChild(div);
                        });
                    } else {
                        tradesContainer.innerHTML = '<p>No recent trades</p>';
                    }
                    
                    document.getElementById('last-update').textContent = new Date().toLocaleTimeString();
                })
                .catch(error => {
                    console.error('Error:', error);
                    document.getElementById('status').innerHTML = '<span class="status-offline">❌ ERROR</span>';
                });
        }
        
        // Refresh every 10 seconds
        setInterval(refreshStatus, 10000);
        
        // Initial load
        document.addEventListener('DOMContentLoaded', refreshStatus);
    </script>
</head>
<body>
    <div class="panel">
        <h1>🤖 Trading Bot Status Panel</h1>
        <div class="metric">
            <span class="metric-label">Status:</span>
            <span id="status" class="metric-value">Loading...</span>
        </div>
        <div class="metric">
            <span class="metric-label">Balance:</span>
            <span id="balance" class="metric-value">Loading...</span>
        </div>
        <div class="metric">
            <span class="metric-label">Current BTC Price:</span>
            <span id="current-price" class="metric-value">Loading...</span>
        </div>
        <div class="metric">
            <span class="metric-label">Total Trades:</span>
            <span id="total-trades" class="metric-value">Loading...</span>
        </div>
        <button class="refresh" onclick="refreshStatus()">🔄 Refresh Now</button>
        <p class="timestamp">Last updated: <span id="last-update">Never</span></p>
    </div>
    
    <div class="panel">
        <h2>📊 Current Positions</h2>
        <pre id="positions">Loading...</pre>
    </div>
    
    <div class="panel">
        <h2>📈 Recent Trades (Last 5)</h2>
        <div id="recent-trades">Loading...</div>
    </div>
</body>
</html>"""
    return Response(content=html, status_code=200, media_type="text/html")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
