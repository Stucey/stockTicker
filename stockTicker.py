import requests
import toml

def getConfig(file):
    with open(file, 'r') as f:
        config = toml.load(f)
        return config

def getCurrentPrice(ticker):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    headers = {"User-Agent": "Mozilla/5.0"}  # mimic a real browser request
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    payload = response.json()
    result = payload["chart"]["result"][0]
    price = result["meta"]["regularMarketPrice"]
    return price

def holdingValue(price, quantity):
    return price*quantity

def getGrowth(price, quantity, unit_cost):
        return (price-unit_cost)*quantity

def getGrowthPer(price, unit_cost):
        return 100*(price-unit_cost)/unit_cost
    
config = getConfig(".toml")
stocks = config['stocks']
for stock in stocks:
    ticker = stock['symbol']
    quantity = stock['quantity']
    unit_cost = stock['unit_cost']
    price = getCurrentPrice(ticker)
    holding = holdingValue(price, quantity)
    growth = getGrowth(price, quantity, unit_cost)
    growth_per = getGrowthPer(price, unit_cost)
    print("Stock Ticker: " + ticker)
    print("Current Price: " + str(round(price,2)))
    print("Current Holding Value: " + str(round(holding,2)))
    print("Growth: " + str(round(growth,2)) + "(" + str(round(growth_per,2)) + ")%")