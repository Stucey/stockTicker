from textual.app import App, ComposeResult
from textual.containers import HorizontalGroup, Vertical, VerticalScroll
from textual.widgets import DataTable, Label, Rule, Digits, Footer, Header
from textual import work
from rich.text import Text

from stockTicker import (
    HEADERS,
    PortfolioSummary,
    get_refresh_interval,
    get_stock_rows,
)


POSITIVE_COLOR = "#72df44"
NEGATIVE_COLOR = "#ff5f5f"
UNCHANGED_COLOR = "#eeeeee"


class PortfolioValue(Vertical):
    """A widget to display total portfolio value."""

    def compose(self) -> ComposeResult:
        yield Label("Portfolio Value")
        yield Digits(id="portfolio-value")


class TodayChange(Vertical):
    """A widget to display today's portfolio change."""

    def compose(self) -> ComposeResult:
        yield Label("Today's Change")
        yield Digits(id="today-change")
        yield Label(id="today-change-percent")


class TotalChange(Vertical):
    """A widget to display total portfolio change."""

    def compose(self) -> ComposeResult:
        yield Label("Total Change")
        yield Digits(id="total-change")
        yield Label(id="total-change-percent")


class SummaryStatistics(HorizontalGroup):
    """Widget for displaying portfolio statistics."""

    def compose(self) -> ComposeResult:
        yield PortfolioValue()
        yield TodayChange()
        yield TotalChange()


def format_currency(value: float, include_sign: bool = False) -> str:
    if not include_sign:
        return f"${value:,.2f}"

    sign = "+" if value > 0 else "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def format_percent(value: float) -> str:
    return f"{value:+.2f}%"


def format_change(value: float, percent: float) -> str:
    """Format a dollar change followed by its percentage in brackets."""
    return (
        f"{format_currency(value, include_sign=True)} "
        f"({format_percent(percent)})"
    )


def change_class(value: float) -> str:
    """Return the CSS class used to colour a signed value."""
    if value > 0:
        return "positive"
    if value < 0:
        return "negative"
    return "unchanged"


def styled_change(value: float, display_value: str) -> Text:
    """Format a table value with the colour matching its sign."""
    colors = {
        "positive": POSITIVE_COLOR,
        "negative": NEGATIVE_COLOR,
        "unchanged": UNCHANGED_COLOR,
    }
    return Text(display_value, style=colors[change_class(value)])


def apply_change_class(widget, value: float) -> None:
    """Replace a widget's previous sign colour with its current one."""
    widget.remove_class("positive", "negative", "unchanged")
    widget.add_class(change_class(value))


class StockTickerApp(App):
    """A Textual app to show stock info."""

    CSS_PATH = "stock_ticker.tcss"
    TITLE = "PORTFOLIO DASHBOARD"

    BINDINGS = [("d", "toggle_dark", "Toggle dark mode")]

    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        yield Header()

        with VerticalScroll():
            yield SummaryStatistics()
            yield Rule(line_style="heavy")
            yield DataTable(id="stock-table")

        yield Footer()

    def on_mount(self) -> None:
        """Configure the table and begin scheduled background refreshes."""
        table = self.query_one("#stock-table", DataTable)
        table.add_columns(*HEADERS)
        table.zebra_stripes = True
        table.cursor_type = "row"

        self._refresh_worker = None
        self.refresh_data()
        self.set_interval(get_refresh_interval(), self.refresh_data)

    def refresh_data(self) -> None:
        """Start a refresh unless the previous one is still running."""
        if self._refresh_worker is None or self._refresh_worker.is_finished:
            self._refresh_worker = self.fetch_stock_rows()

    @work(thread=True, group="portfolio-refresh", exit_on_error=False)
    def fetch_stock_rows(self) -> None:
        """Fetch market data off the UI thread."""
        try:
            stock_rows = get_stock_rows()
        except Exception as error:
            self.call_from_thread(
                self.notify,
                f"Portfolio refresh failed: {error}",
                severity="error",
            )
            return

        self.call_from_thread(self.update_display, stock_rows)

    def update_display(self, stock_rows) -> None:
        """Update the summary and holdings table with freshly fetched data."""

        summary = PortfolioSummary.from_rows(stock_rows)

        self.query_one("#portfolio-value", Digits).update(
            format_currency(summary.total_value)
        )
        today_change = self.query_one("#today-change", Digits)
        today_change.update(format_currency(summary.day_change, include_sign=True))
        apply_change_class(today_change, summary.day_change)

        today_change_percent = self.query_one("#today-change-percent", Label)
        today_change_percent.update(format_percent(summary.day_change_percent))
        apply_change_class(today_change_percent, summary.day_change_percent)

        total_change = self.query_one("#total-change", Digits)
        total_change.update(format_currency(summary.total_change, include_sign=True))
        apply_change_class(total_change, summary.total_change)

        total_change_percent = self.query_one("#total-change-percent", Label)
        total_change_percent.update(format_percent(summary.total_change_percent))
        apply_change_class(total_change_percent, summary.total_change_percent)

        table = self.query_one("#stock-table", DataTable)
        table.clear()
        table_rows = []
        for row in stock_rows:
            cells = list(row.as_tuple(summary.total_value))
            cells[8] = styled_change(
                row.gain_loss,
                format_change(row.gain_loss, row.gain_loss_percent),
            )
            cells[9] = styled_change(
                row.today_gain_loss,
                format_change(
                    row.today_gain_loss,
                    row.today_gain_loss_percent,
                ),
            )
            table_rows.append(cells)

        table.add_rows(table_rows)

    def action_toggle_dark(self) -> None:
        """An action to toggle dark mode."""
        self.theme = (
            "textual-dark" if self.theme == "textual-light" else "textual-light"
        )


if __name__ == "__main__":
    app = StockTickerApp()
    app.run()
