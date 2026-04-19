# Blofin Alert System - FREE TradingView Alternative

A custom, free alert system for Blofin cryptocurrency exchange that replaces TradingView Pro+ ($30+/month) with unlimited alerts, 30-second checks, and any indicator support.

## 🚀 Features

- **FREE Forever** - No subscription fees, no rate limits
- **30-Second Checks** - Faster than TradingView's 1-minute minimum
- **Unlimited Alerts** - Define as many rules as you want
- **Any Indicator** - RSI, MACD, Bollinger Bands, Moving Averages, custom
- **Paper Trading** - Test strategies risk-free
- **Real Trading** - Ready for live execution with Blofin API
- **Webhook Server** - Compatible with TradingView alerts
- **Live Dashboard** - Real-time monitoring panel

## 📦 Installation

```bash
# Clone repository
git clone https://github.com/chkymonk-co-uk/devOps.git
cd devOps/blofin-alert-system

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp examples/.env.example .env
# Edit .env with your Blofin API credentials
```

## 🔧 Configuration

### 1. Blofin API Credentials

Get your API key from [Blofin](https://www.blofin.com) with **Transaction permissions** enabled.

Create `blofin-api.txt`:
```
API_KEY=your_api_key_here
API_SECRET=your_api_secret_here  
PASSPHRASE=your_passphrase_here
SUBACCOUNT_UID=your_subaccount_uid  # Optional
```

### 2. Alert Rules

Edit `src/alerts/rules.yaml` to define your trading rules:

```yaml
alerts:
  - name: "mean_reversion_buy"
    description: "Buy on fast MA crossing above slow MA"
    condition: "sma_5 > sma_10"
    action: "buy"
    size: 0.01
    enabled: true
    
  - name: "rsi_oversold_buy"
    description: "Buy when RSI is oversold"
    condition: "rsi(14) < 30 and sma_5 > sma_10"
    action: "buy"
    size: 0.01
    enabled: true
```

### 3. Risk Management

Configure risk limits in `rules.yaml`:

```yaml
risk_management:
  max_open_positions: 5
  max_position_size_btc: 0.10
  stop_loss_percent: 2.0
  take_profit_percent: 3.0
```

## 🚀 Usage

### Paper Trading (Demo Mode)

```bash
# Start alert bot (30-second checks)
python src/alerts/alert_bot.py

# Or run with custom config
python src/alerts/alert_bot.py --config custom_rules.yaml
```

### Webhook Server (TradingView Compatible)

```bash
# Start FastAPI server on port 8000
cd src/webhooks
python webhook_server.py
```

TradingView webhook URL: `http://your-server:8000/webhook`  
Passphrase: `your-secret-passphrase` (configured in webhook_server.py)

### Live Dashboard

Access real-time trading dashboard:
- **JSON API:** `http://localhost:8000/bot-status`
- **HTML Panel:** `http://localhost:8000/bot-panel` (auto-refreshes)

## 📊 Alert Conditions

Supported indicators and conditions:

```python
# Price conditions
price > 72000
price < 71000

# Technical indicators  
rsi(14) < 30  # RSI oversold
rsi(14) > 70  # RSI overbought
macd > signal  # MACD bullish crossover
macd < signal  # MACD bearish crossover
close < bb_lower  # Bollinger Band oversold
close > bb_upper  # Bollinger Band overbought
sma_5 > sma_10  # Fast MA above slow MA (bullish)
sma_5 < sma_10  # Fast MA below slow MA (bearish)

# Combined conditions (AND logic)
price > 72000 and sma_5 > sma_10
rsi(14) < 30 and macd > signal
```

## 🏗️ Architecture

```
blofin-alert-system/
├── src/
│   ├── exchange/           # Blofin API client & paper trader
│   ├── alerts/             # Custom alert engine (YAML + Python)
│   ├── strategies/         # Trading strategies (mean reversion, etc.)
│   └── webhooks/           # FastAPI server for TradingView
├── examples/               # Example configurations
├── tests/                  # Unit tests
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## 🔒 Security Notes

- **Never commit** `blofin-api.txt` or `.env` files
- Use `.gitignore` to exclude sensitive files
- Paper trading is enabled by default
- Enable real trading only after thorough testing
- Use strong passphrases for webhook endpoints

## 📈 Performance

- **Check Interval:** 30 seconds (configurable)
- **Latency:** < 100ms per alert evaluation
- **State Persistence:** Automatic save after every trade
- **Error Handling:** Graceful recovery from API failures

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built for the [chkymonk-co-uk](https://github.com/chkymonk-co-uk) organization
- Inspired by the need for free, flexible trading automation
- Thanks to the Blofin API team for their excellent documentation

## 🆘 Support

- Issues: [GitHub Issues](https://github.com/chkymonk-co-uk/devOps/issues)
- Documentation: [In-code comments](src/) and examples
- Community: [Discord/Slack channel] - Coming soon!