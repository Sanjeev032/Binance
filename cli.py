"""
cli.py — CLI entrypoint using Typer + Rich for a polished trading UX.

Usage:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3200
    python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.001 --price 65000 --stop-price 64800
"""

from __future__ import annotations

import os
import sys
from typing import Optional

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

import typer
from dotenv import load_dotenv
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from client import BinanceClient, BinanceAPIError, BinanceNetworkError
from logging_config import get_logger, setup_logging
from orders import OrderRequest, OrderResult, place_order
from validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

load_dotenv()
setup_logging()
logger = get_logger(__name__)

app = typer.Typer(
    name="trading-bot",
    help="Binance Futures Testnet CLI trading bot",
    add_completion=False,
    pretty_exceptions_enable=False,
)
console = Console()
err_console = Console(stderr=True)

# ── Palette ────────────────────────────────────────────────────────────────── #
C_HEADER   = "bold cyan"
C_SUCCESS  = "bold green"
C_ERROR    = "bold red"
C_WARN     = "bold yellow"
C_DIM      = "dim white"
C_ACCENT   = "bright_cyan"
C_GOLD     = "bold yellow"


def _print_request_summary(req: OrderRequest) -> None:
    table = Table(
        title="[bold cyan]Order Request[/bold cyan]",
        box=box.ROUNDED,
        border_style="cyan",
        show_header=False,
        padding=(0, 2),
        min_width=46,
    )
    table.add_column("Field", style="dim white", no_wrap=True)
    table.add_column("Value", style="bold white")

    rows = [
        ("Symbol",   req.symbol),
        ("Side",     f"[green]{req.side}[/green]" if req.side == "BUY" else f"[red]{req.side}[/red]"),
        ("Type",     req.order_type),
        ("Quantity", req.quantity),
    ]
    if req.price:
        rows.append(("Price", req.price))
    if req.stop_price:
        rows.append(("Stop Price", req.stop_price))

    for k, v in rows:
        table.add_row(k, v)

    console.print()
    console.print(table)


def _print_order_result(result: OrderResult) -> None:
    status_color = {
        "FILLED": "green",
        "NEW": "cyan",
        "PARTIALLY_FILLED": "yellow",
        "CANCELED": "red",
        "REJECTED": "red",
        "EXPIRED": "dim",
    }.get(result.status, "white")

    table = Table(
        title="[bold green]Order Response[/bold green]",
        box=box.ROUNDED,
        border_style="green",
        show_header=False,
        padding=(0, 2),
        min_width=46,
    )
    table.add_column("Field", style="dim white", no_wrap=True)
    table.add_column("Value", style="bold white")

    table.add_row("Order ID",     str(result.order_id))
    table.add_row("Symbol",       result.symbol)
    table.add_row("Side",         f"[green]{result.side}[/green]" if result.side == "BUY" else f"[red]{result.side}[/red]")
    table.add_row("Type",         result.order_type)
    table.add_row("Status",       f"[{status_color}]{result.status}[/{status_color}]")
    table.add_row("Executed Qty", result.executed_qty)
    if result.avg_price:
        table.add_row("Avg Price", result.avg_price)

    console.print()
    console.print(table)


def _print_banner() -> None:
    banner = Text()
    banner.append("  ◈ ", style="bold cyan")
    banner.append("Binance Futures Testnet", style="bold white")
    banner.append("  ◈", style="bold cyan")
    console.print(Panel(banner, border_style="cyan", padding=(0, 1)))


def _abort(msg: str) -> None:
    err_console.print(f"\n  [bold red]✖  Error:[/bold red] {msg}\n")
    logger.error("Aborted: %s", msg)
    raise typer.Exit(code=1)


# ── Main command ────────────────────────────────────────────────────────────── #

@app.command()
def trade(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair, e.g. BTCUSDT"),
    side: str   = typer.Option(..., "--side",   "-d", help="BUY or SELL"),
    order_type: str = typer.Option(..., "--type", "-t", help="MARKET | LIMIT | STOP_LIMIT"),
    quantity: str   = typer.Option(..., "--quantity", "-q", help="Order quantity"),
    price: Optional[str]      = typer.Option(None, "--price",      "-p", help="Limit price (LIMIT/STOP_LIMIT)"),
    stop_price: Optional[str] = typer.Option(None, "--stop-price", "-sp", help="Stop trigger price (STOP_LIMIT only)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Validate and print request without sending"),
) -> None:
    """Place a futures order on the Binance Testnet."""

    _print_banner()

    # ── 1. Validate inputs ───────────────────────────────────────────────── #
    try:
        sym   = validate_symbol(symbol)
        sd    = validate_side(side)
        otype = validate_order_type(order_type)
        qty   = validate_quantity(quantity)
        prc   = validate_price(price, otype)
        sprc  = validate_stop_price(stop_price, otype)
    except ValidationError as exc:
        _abort(str(exc))
        return  # unreachable, satisfies type checker

    req = OrderRequest(
        symbol=sym,
        side=sd,
        order_type=otype,
        quantity=qty,
        price=prc,
        stop_price=sprc,
    )

    _print_request_summary(req)
    logger.info("Request validated: %s", req)

    if dry_run:
        console.print(f"\n  [{C_WARN}]⚡ Dry-run mode — no order sent.[/{C_WARN}]\n")
        return

    # ── 2. Load credentials ──────────────────────────────────────────────── #
    api_key    = os.getenv("BINANCE_TESTNET_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_TESTNET_API_SECRET", "").strip()

    if not api_key or not api_secret:
        _abort(
            "API credentials not found. "
            "Set BINANCE_TESTNET_API_KEY and BINANCE_TESTNET_API_SECRET in your .env file."
        )
        return

    # ── 3. Execute ───────────────────────────────────────────────────────── #
    console.print(f"\n  [{C_DIM}]Connecting to Binance Futures Testnet…[/{C_DIM}]")

    try:
        with BinanceClient(api_key, api_secret) as client:
            result = place_order(client, req)

    except BinanceAPIError as exc:
        _abort(f"Binance API error [{exc.status_code}]: {exc.message}")
        return

    except BinanceNetworkError as exc:
        _abort(f"Network error — check your connection: {exc}")
        return

    except Exception as exc:
        logger.exception("Unexpected error during order placement")
        _abort(f"Unexpected error: {exc}")
        return

    # ── 4. Print result ──────────────────────────────────────────────────── #
    _print_order_result(result)

    if result.status in ("FILLED", "NEW", "PARTIALLY_FILLED"):
        console.print(
            f"\n  [{C_SUCCESS}]✔  Order placed successfully![/{C_SUCCESS}]  "
            f"[{C_DIM}]ID: {result.order_id}[/{C_DIM}]\n"
        )
        logger.info("SUCCESS | orderId=%s status=%s", result.order_id, result.status)
    else:
        console.print(
            f"\n  [{C_WARN}]⚠  Order status: {result.status}[/{C_WARN}]\n"
        )
        logger.warning("Order returned status=%s | orderId=%s", result.status, result.order_id)


# ── Entry ────────────────────────────────────────────────────────────────────── #

if __name__ == "__main__":
    app()
