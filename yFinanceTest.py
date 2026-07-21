import yfinance as yf
ticker = yf.Ticker("A200.AX")
info = ticker.info  # or fast_info for a lighter set
print({
  "Previous Close": info.get("previousClose"),
  "Open": info.get("open"),
  "Day Range": f'{info.get("dayLow")} - {info.get("dayHigh")}',
  "52 Week Range": f'{info.get("fiftyTwoWeekLow")} - {info.get("fiftyTwoWeekHigh")}',
  "Volume": info.get("volume"),
  "Market Cap": info.get("marketCap"),
  "PE Ratio (TTM)": info.get("trailingPE"),
  "EPS (TTM)": info.get("trailingEps"),
})
