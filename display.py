from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text
from rich import box

console = Console()


def wind_direction_label(degrees: float) -> str:
    dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    idx = round(degrees / 45) % 8
    return dirs[idx]


def display_current(location: dict, current: dict):
    """Render current weather panel."""
    temp_color = "red" if current["temp"] > 35 else "yellow" if current["temp"] > 25 else "cyan" if current["temp"] > 10 else "blue"

    title = Text(f"  {current['icon']}  {location['name']}, {location['country']}", style="bold white")

    lines = [
        f"[bold {temp_color}]{current['temp']}°C[/]  [dim]Feels like {current['feels_like']}°C[/]",
        f"[bold]{current['description']}[/]",
        "",
        f"💧 Humidity:     [cyan]{current['humidity']}%[/]",
        f"💨 Wind:         [green]{current['wind_speed']} km/h {wind_direction_label(current['wind_dir'])}[/]",
        f"🌧️  Precipitation: [blue]{current['precipitation']} mm[/]",
        f"📊 Pressure:     [magenta]{current['pressure']} hPa[/]",
        f"👁️  Visibility:   [white]{current['visibility'] / 1000:.1f} km[/]" if isinstance(current['visibility'], (int, float)) else f"👁️  Visibility:   [white]N/A[/]",
        "",
        f"[dim]Updated: {datetime.now().strftime('%H:%M:%S')}[/]",
    ]

    panel = Panel(
        "\n".join(lines),
        title=title,
        border_style="bright_blue",
        padding=(1, 2),
        expand=False,
    )
    console.print(panel)


def display_forecast(forecast: list):
    """Render 5-day forecast as a table."""
    table = Table(
        title="📅  5-Day Forecast",
        box=box.ROUNDED,
        border_style="bright_blue",
        header_style="bold cyan",
        show_lines=True,
        expand=False,
    )

    table.add_column("Date", style="bold white", justify="center", min_width=12)
    table.add_column("Condition", justify="center", min_width=20)
    table.add_column("High", justify="center", style="red", min_width=8)
    table.add_column("Low", justify="center", style="blue", min_width=8)
    table.add_column("Rain", justify="center", style="cyan", min_width=8)
    table.add_column("Wind Max", justify="center", style="green", min_width=10)
    table.add_column("Sunrise", justify="center", style="yellow", min_width=8)
    table.add_column("Sunset", justify="center", style="magenta", min_width=8)

    for day in forecast:
        date_obj = datetime.strptime(day["date"], "%Y-%m-%d")
        date_label = date_obj.strftime("%a, %b %d")

        table.add_row(
            date_label,
            f"{day['icon']}  {day['description']}",
            f"{day['max_temp']}°C",
            f"{day['min_temp']}°C",
            f"{day['precipitation']} mm",
            f"{day['wind_max']} km/h",
            day["sunrise"],
            day["sunset"],
        )

    console.print(table)


def display_header():
    """Print app banner."""
    header = Text()
    header.append("  🌤️  Personal Weather Dashboard  ", style="bold white on blue")
    header.append("  Powered by Open-Meteo  ", style="dim white on blue")
    console.print()
    console.print(header, justify="center")
    console.print()


def display_error(msg: str):
    console.print(Panel(f"[bold red]❌ Error:[/] {msg}", border_style="red"))


def display_loading(city: str):
    console.print(f"\n[dim]🔍 Fetching weather for [bold]{city}[/bold]...[/]\n")