import requests

tickers = ["A200.AX", "BGBL.AX"]
for ticker in tickers:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    headers = {"User-Agent": "Mozilla/5.0"}  # mimic a real browser request
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    payload = response.json()
    result = payload["chart"]["result"][0]
    price = result["meta"]["regularMarketPrice"]
    print(price)