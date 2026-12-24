# Stocks of interest. An optional watchlist.py replaces this list; see the README.
TICKERS = ["AAPL", "NVDA", "TSLA"]
SECONDS_PER_SLIDE = 10

# One slide shows whichever of these is up the most today. It is a ranking, not advice.
AI_STOCKS = ["NVDA", "AMD", "AVGO", "TSM", "ASML", "MU", "ARM", "QCOM", "INTC", "MRVL",
             "LRCX", "AMAT", "KLAC", "SNDK", "GOOGL", "MSFT", "META", "AMZN", "PLTR", "ORCL"]

# The screen is off between these hours (24-hour clock). None keeps it on all night.
NIGHT = (23, 8)
UTC_OFFSET = 5.5  # hours; 5.5 is India
# Switching the display off and on at night, the phone page (http://blip.local) or pressing BOOT on the
# board wakes it for this long. Music keeps it awake too.
AWAKE_MINUTES = 10
