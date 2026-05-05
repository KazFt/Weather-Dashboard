import sys
import time
from display import (
    console, display_header, display_current,
    display_forecast, display_error, display_loading
)
from weather import get_coordinates, get_weather, parse_weather

FAVORITES_FILE = "favorites.txt"


def load_favorites() -> list:
    try:
        with open(FAVORITES_FILE, "r") as f:
            return [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        return []


def save_favorite(city: str):
    favorites = load_favorites()
    if city.lower() not in [f.lower() for f in favorites]:
        with open(FAVORITES_FILE, "a") as f:
            f.write(city + "\n")
        console.print(f"[green]✅ '{city}' saved to favorites![/]")
    else:
        console.print(f"[yellow]'{city}' is already in favorites.[/]")


def show_favorites():
    favorites = load_favorites()
    if not favorites:
        console.print("[dim]No favorites saved yet.[/]")
        return
    console.print("\n[bold cyan]⭐ Your Favorites:[/]")
    for i, city in enumerate(favorites, 1):
        console.print(f"  {i}. {city}")
    console.print()


def fetch_and_display(city: str):
    display_loading(city)
    try:
        location = get_coordinates(city)
        if not location:
            display_error(f"City '{city}' not found. Try a different name.")
            return False

        raw = get_weather(location["lat"], location["lon"], location["timezone"])
        current, forecast = parse_weather(raw)

        display_current(location, current)
        display_forecast(forecast)
        return True

    except ConnectionError as e:
        display_error(str(e))
        return False


def print_menu():
    console.print("\n[bold white]Options:[/]")
    console.print("  [cyan]s[/]  → Search a city")
    console.print("  [cyan]f[/]  → View favorites")
    console.print("  [cyan]a[/]  → Add last city to favorites")
    console.print("  [cyan]r[/]  → Refresh current city")
    console.print("  [cyan]q[/]  → Quit")
    console.print()


def main():
    display_header()

    # Allow quick city arg: python main.py "Manila"
    if len(sys.argv) > 1:
        city = " ".join(sys.argv[1:])
        fetch_and_display(city)
        return

    last_city = None

    while True:
        print_menu()
        choice = console.input("[bold yellow]Enter option or city name:[/] ").strip()

        if not choice:
            continue

        if choice.lower() == "q":
            console.print("\n[dim]👋 Goodbye! Stay weather-aware.[/]\n")
            break

        elif choice.lower() == "f":
            show_favorites()
            favorites = load_favorites()
            if favorites:
                pick = console.input("[dim]Enter city number to view (or press Enter to skip):[/] ").strip()
                if pick.isdigit() and 1 <= int(pick) <= len(favorites):
                    last_city = favorites[int(pick) - 1]
                    fetch_and_display(last_city)

        elif choice.lower() == "a":
            if last_city:
                save_favorite(last_city)
            else:
                console.print("[yellow]No city searched yet.[/]")

        elif choice.lower() == "r":
            if last_city:
                fetch_and_display(last_city)
            else:
                console.print("[yellow]No city searched yet.[/]")

        elif choice.lower() == "s":
            city = console.input("[bold]Enter city name:[/] ").strip()
            if city:
                success = fetch_and_display(city)
                if success:
                    last_city = city

        else:
            # Treat any non-option input as a city name
            success = fetch_and_display(choice)
            if success:
                last_city = choice


if __name__ == "__main__":
    main()