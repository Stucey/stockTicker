import sys

from dataclasses import dataclass
from typing import Any, Mapping

import requests
import toml
import yfinance as yf

DEFAULT_CONFIG_FILE = ".toml"


HEADERS = (
    "#",
    "Ticker",
    "Name",
    "Shares",
    "Current Price",
    "Unit Cost",
    "Value",
    "% of Portfolio",
    "Total Gain / Loss",
    "Today's Gain / Loss",
)


@dataclass(frozen=True)
class Holding:
    symbol: str
    quantity: float
    unit_cost: float

    @classmethod
    def from_config(cls, stock: Mapping[str, Any]) -> "Holding":
        return cls(
            symbol=stock["symbol"],
            quantity=float(stock["quantity"]),
            unit_cost=float(stock["unit_cost"]),
        )


@dataclass(frozen=True)
class StockRow:
    number: int
    holding: Holding
    name: str
    price: float
    previous_close: float

    @property
    def value(self) -> float:
        return holding_value(self.price, self.holding.quantity)

    @property
    def gain_loss(self) -> float:
        return get_growth(self.price, self.holding.quantity, self.holding.unit_cost)

    @property
    def gain_loss_percent(self) -> float:
        return get_growth_per(self.price, self.holding.unit_cost)

    @property
    def today_gain_loss(self) -> float:
        return get_growth(
            self.price,
            self.holding.quantity,
            self.previous_close,
        )

    @property
    def today_gain_loss_percent(self) -> float:
        return get_growth_per(self.price, self.previous_close)

    def portfolio_percent(self, total_portfolio_value: float) -> float:
        if total_portfolio_value == 0:
            return 0
        return 100 * self.value / total_portfolio_value

    def as_tuple(self, total_portfolio_value: float) -> tuple:
        return (
            self.number,
            self.holding.symbol,
            self.name,
            self.holding.quantity,
            self.price,
            self.holding.unit_cost,
            self.value,
            self.portfolio_percent(total_portfolio_value),
            f"{self.gain_loss} ({self.gain_loss_percent:.2f}%)",
            f"{self.today_gain_loss} ({self.today_gain_loss_percent:.2f}%)",
        )


@dataclass(frozen=True)
class PortfolioSummary:
    total_value: float
    total_cost: float
    total_gain_loss: float
    total_gain_loss_percent: float
    day_change: float
    day_change_percent: float

    @property
    def total_change(self) -> float:
        return self.total_gain_loss

    @property
    def total_change_percent(self) -> float:
        return self.total_gain_loss_percent

    @classmethod
    def from_rows(cls, rows: list[StockRow]) -> "PortfolioSummary":
        total_value = sum(row.value for row in rows)
        total_cost = sum(
            row.holding.quantity * row.holding.unit_cost for row in rows
        )
        total_gain_loss = total_value - total_cost

        previous_value = sum(
            row.previous_close * row.holding.quantity for row in rows
        )
        day_change = total_value - previous_value

        return cls(
            total_value=total_value,
            total_cost=total_cost,
            total_gain_loss=total_gain_loss,
            total_gain_loss_percent=(
                100 * total_gain_loss / total_cost if total_cost else 0
            ),
            day_change=day_change,
            day_change_percent=(
                100 * day_change / previous_value if previous_value else 0
            ),
        )


def get_config(file):
    with open(file, "r") as f:
        return toml.load(f)


def get_refresh_interval(config_file=DEFAULT_CONFIG_FILE) -> float:
    """Return the configured refresh interval in seconds."""
    value = get_config(config_file).get("refresh_interval", 30)

    if isinstance(value, bool):
        raise ValueError("refresh_interval must be a positive number")

    try:
        interval = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError("refresh_interval must be a positive number") from error

    if interval <= 0:
        raise ValueError("refresh_interval must be greater than zero")

    return interval


def get_current_price(ticker):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    headers = {"User-Agent": "Mozilla/5.0"}

    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()

    payload = response.json()
    result = payload["chart"]["result"][0]

    return result["meta"]["regularMarketPrice"]


def holding_value(price, quantity):
    return price * quantity


def get_growth(price, quantity, unit_cost):
    return (price - unit_cost) * quantity


def get_growth_per(price, unit_cost):
    if unit_cost == 0:
        return 0
    return 100 * (price - unit_cost) / unit_cost


def get_stock_rows(config_file=DEFAULT_CONFIG_FILE) -> list[StockRow]:
    config = get_config(config_file)
    stock_rows = []

    for number, stock_config in enumerate(config["stocks"], start=1):
        holding = Holding.from_config(stock_config)
        info = yf.Ticker(holding.symbol).info

        stock_row = StockRow(
            number=number,
            holding=holding,
            name=info["longName"],
            price=get_current_price(holding.symbol),
            previous_close=info["previousClose"],
        )

        stock_rows.append(stock_row)

    return stock_rows


def get_rows(config_file=DEFAULT_CONFIG_FILE):
    stock_rows = get_stock_rows(config_file)
    total_portfolio_value = sum(row.value for row in stock_rows)

    return [
        HEADERS,
        *(row.as_tuple(total_portfolio_value) for row in stock_rows),
    ]


if __name__ == "__main__":
    config_file = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CONFIG_FILE
    rows = get_rows(config_file)

    for row in rows:
        print(row)

    stock_rows = get_stock_rows()
    summary = PortfolioSummary.from_rows(stock_rows)

    print(summary.total_value)
    print(summary.day_change)
    print(summary.day_change_percent)
    print(summary.total_change)
    print(summary.total_change_percent)
