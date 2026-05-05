import tkinter as tk
from tkinter import ttk, messagebox
import threading
import requests
from datetime import datetime

# ─── API ───────────────────────────────────────────────────────────────────────

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL   = "https://api.open-meteo.com/v1/forecast"

WMO_CODES = {
    0:  ("Clear Sky",              "☀️"),
    1:  ("Mainly Clear",           "🌤️"),
    2:  ("Partly Cloudy",          "⛅"),
    3:  ("Overcast",               "☁️"),
    45: ("Foggy",                  "🌫️"),
    48: ("Icy Fog",                "🌫️"),
    51: ("Light Drizzle",          "🌦️"),
    53: ("Drizzle",                "🌦️"),
    55: ("Heavy Drizzle",          "🌧️"),
    61: ("Slight Rain",            "🌧️"),
    63: ("Rain",                   "🌧️"),
    65: ("Heavy Rain",             "🌧️"),
    71: ("Slight Snow",            "🌨️"),
    73: ("Snow",                   "❄️"),
    75: ("Heavy Snow",             "❄️"),
    80: ("Showers",                "🌦️"),
    82: ("Violent Showers",        "⛈️"),
    95: ("Thunderstorm",           "⛈️"),
    99: ("Thunderstorm w/ Hail",   "⛈️"),
}

FAVORITES_FILE = "favorites.txt"


def get_coordinates(city):
    r = requests.get(GEOCODING_URL, params={"name": city, "count": 1, "language": "en", "format": "json"}, timeout=10)
    r.raise_for_status()
    data = r.json()
    if not data.get("results"):
        return None
    res = data["results"][0]
    return {"name": res["name"], "country": res.get("country",""), "lat": res["latitude"], "lon": res["longitude"], "timezone": res.get("timezone","auto")}


def get_weather(lat, lon, timezone):
    params = {
        "latitude": lat, "longitude": lon, "timezone": timezone,
        "current": ["temperature_2m","relative_humidity_2m","apparent_temperature",
                    "weathercode","windspeed_10m","winddirection_10m","precipitation","surface_pressure"],
        "daily":   ["weathercode","temperature_2m_max","temperature_2m_min",
                    "precipitation_sum","windspeed_10m_max","sunrise","sunset"],
        "forecast_days": 6, "wind_speed_unit": "kmh",
    }
    r = requests.get(WEATHER_URL, params=params, timeout=10)
    r.raise_for_status()
    return r.json()


def parse_weather(data):
    c = data["current"]
    d = data["daily"]
    code = c.get("weathercode", 0)
    desc, icon = WMO_CODES.get(code, ("Unknown","🌡️"))
    current = {
        "temp": c["temperature_2m"], "feels_like": c["apparent_temperature"],
        "humidity": c["relative_humidity_2m"], "wind": c["windspeed_10m"],
        "precip": c["precipitation"], "pressure": c["surface_pressure"],
        "desc": desc, "icon": icon,
    }
    forecast = []
    for i in range(1, 6):
        dc, di = WMO_CODES.get(d["weathercode"][i], ("Unknown","🌡️"))
        sunrise = d["sunrise"][i].split("T")[1] if "T" in d["sunrise"][i] else d["sunrise"][i]
        sunset  = d["sunset"][i].split("T")[1]  if "T" in d["sunset"][i]  else d["sunset"][i]
        forecast.append({
            "date": d["time"][i], "max": d["temperature_2m_max"][i], "min": d["temperature_2m_min"][i],
            "precip": d["precipitation_sum"][i], "wind": d["windspeed_10m_max"][i],
            "sunrise": sunrise, "sunset": sunset, "desc": dc, "icon": di,
        })
    return current, forecast


def load_favorites():
    try:
        with open(FAVORITES_FILE) as f:
            return [l.strip() for l in f if l.strip()]
    except FileNotFoundError:
        return []


def save_favorite(city):
    favs = load_favorites()
    if city.lower() not in [f.lower() for f in favs]:
        with open(FAVORITES_FILE, "a") as f:
            f.write(city + "\n")
        return True
    return False


# ─── GUI ───────────────────────────────────────────────────────────────────────

BG       = "#1c1c2e"
CARD     = "#2a2a3e"
ACCENT   = "#4f8ef7"
TEXT     = "#e0e0f0"
SUBTEXT  = "#9090b0"
WHITE    = "#ffffff"
GREEN    = "#4caf50"
RED      = "#ef5350"
YELLOW   = "#ffd54f"

FONT_TITLE  = ("Segoe UI", 22, "bold")
FONT_TEMP   = ("Segoe UI", 48, "bold")
FONT_H2     = ("Segoe UI", 13, "bold")
FONT_BODY   = ("Segoe UI", 11)
FONT_SMALL  = ("Segoe UI", 9)
FONT_BTN    = ("Segoe UI", 10, "bold")


class WeatherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("🌤️ Personal Weather Dashboard")
        self.geometry("820x680")
        self.minsize(700, 600)
        self.configure(bg=BG)
        self.resizable(True, True)

        self.last_city    = None
        self.last_location = None

        self._build_ui()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build_ui(self):
        # ── Header ──
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=20, pady=(18, 0))

        tk.Label(hdr, text="🌤️ Weather Dashboard", font=FONT_TITLE, bg=BG, fg=WHITE).pack(side="left")

        # Search bar (right side of header)
        search_frame = tk.Frame(hdr, bg=BG)
        search_frame.pack(side="right")

        self.search_var = tk.StringVar()
        entry = tk.Entry(search_frame, textvariable=self.search_var, font=FONT_BODY,
                         bg=CARD, fg=WHITE, insertbackground=WHITE,
                         relief="flat", width=22, bd=6)
        entry.pack(side="left", padx=(0, 6))
        entry.bind("<Return>", lambda e: self._search())

        tk.Button(search_frame, text="Search", command=self._search,
                  font=FONT_BTN, bg=ACCENT, fg=WHITE, relief="flat",
                  padx=12, pady=4, cursor="hand2").pack(side="left", padx=(0,6))

        tk.Button(search_frame, text="⭐ Save", command=self._save_favorite,
                  font=FONT_BTN, bg="#5a4fcf", fg=WHITE, relief="flat",
                  padx=10, pady=4, cursor="hand2").pack(side="left")

        # ── Favorites bar ──
        fav_frame = tk.Frame(self, bg=BG)
        fav_frame.pack(fill="x", padx=20, pady=(8, 0))

        tk.Label(fav_frame, text="Favorites:", font=FONT_SMALL, bg=BG, fg=SUBTEXT).pack(side="left", padx=(0,6))
        self.fav_frame_inner = tk.Frame(fav_frame, bg=BG)
        self.fav_frame_inner.pack(side="left")
        self._refresh_fav_buttons()

        # ── Status label ──
        self.status_var = tk.StringVar(value="Enter a city name to get started.")
        tk.Label(self, textvariable=self.status_var, font=FONT_SMALL, bg=BG, fg=SUBTEXT).pack(pady=(6,0))

        # ── Current weather card ──
        self.current_card = tk.Frame(self, bg=CARD, bd=0, relief="flat")
        self.current_card.pack(fill="x", padx=20, pady=(10,0))

        # Left: icon + description
        left = tk.Frame(self.current_card, bg=CARD)
        left.pack(side="left", padx=24, pady=18)

        self.lbl_icon = tk.Label(left, text="—", font=("Segoe UI Emoji", 52), bg=CARD, fg=WHITE)
        self.lbl_icon.pack()
        self.lbl_desc = tk.Label(left, text="", font=FONT_H2, bg=CARD, fg=SUBTEXT)
        self.lbl_desc.pack()

        # Center: temperature
        center = tk.Frame(self.current_card, bg=CARD)
        center.pack(side="left", padx=10, pady=18)

        self.lbl_city = tk.Label(center, text="—", font=FONT_H2, bg=CARD, fg=ACCENT)
        self.lbl_city.pack(anchor="w")
        self.lbl_temp = tk.Label(center, text="—", font=FONT_TEMP, bg=CARD, fg=WHITE)
        self.lbl_temp.pack(anchor="w")
        self.lbl_feels = tk.Label(center, text="", font=FONT_BODY, bg=CARD, fg=SUBTEXT)
        self.lbl_feels.pack(anchor="w")

        # Right: stats grid
        right = tk.Frame(self.current_card, bg=CARD)
        right.pack(side="right", padx=24, pady=18)

        self.stat_labels = {}
        stats = [("💧 Humidity", "humidity"), ("💨 Wind", "wind"),
                 ("🌧️ Precipitation", "precip"), ("📊 Pressure", "pressure")]
        for row, (label, key) in enumerate(stats):
            tk.Label(right, text=label, font=FONT_SMALL, bg=CARD, fg=SUBTEXT).grid(row=row, column=0, sticky="w", pady=3)
            lbl = tk.Label(right, text="—", font=FONT_BODY, bg=CARD, fg=WHITE)
            lbl.grid(row=row, column=1, sticky="w", padx=(10,0), pady=3)
            self.stat_labels[key] = lbl

        # ── Last updated ──
        self.lbl_updated = tk.Label(self, text="", font=FONT_SMALL, bg=BG, fg=SUBTEXT)
        self.lbl_updated.pack(anchor="e", padx=22)

        # ── 5-Day Forecast ──
        tk.Label(self, text="5-Day Forecast", font=FONT_H2, bg=BG, fg=WHITE).pack(anchor="w", padx=22, pady=(14,4))

        self.forecast_frame = tk.Frame(self, bg=BG)
        self.forecast_frame.pack(fill="x", padx=20, pady=(0,10))

        self.forecast_cards = []
        for i in range(5):
            card = self._make_forecast_card(self.forecast_frame, i)
            self.forecast_cards.append(card)

        # ── Refresh button ──
        tk.Button(self, text="🔄  Refresh", command=self._refresh,
                  font=FONT_BTN, bg=CARD, fg=ACCENT, relief="flat",
                  padx=14, pady=5, cursor="hand2").pack(pady=(0,14))

    def _make_forecast_card(self, parent, col):
        card = tk.Frame(parent, bg=CARD, bd=0, relief="flat", width=130)
        card.grid(row=0, column=col, padx=5, sticky="nsew")
        parent.columnconfigure(col, weight=1)

        labels = {}
        for key, fg_color in [("date", ACCENT), ("icon", WHITE), ("desc", SUBTEXT),
                               ("max", RED), ("min", "#64b5f6"),
                               ("precip", "#80cbc4"), ("sunrise", YELLOW), ("sunset", YELLOW)]:
            font = ("Segoe UI Emoji", 20) if key == "icon" else FONT_SMALL if key in ("desc","sunrise","sunset") else FONT_BODY
            lbl = tk.Label(card, text="—", font=font, bg=CARD, fg=fg_color, wraplength=120)
            lbl.pack(pady=1 if key not in ("icon","date") else 3)
            labels[key] = lbl

        return labels

    # ── Actions ───────────────────────────────────────────────────────────────

    def _search(self):
        city = self.search_var.get().strip()
        if not city:
            messagebox.showwarning("No City", "Please enter a city name.")
            return
        self.last_city = city
        self._fetch_weather(city)

    def _refresh(self):
        if self.last_city:
            self._fetch_weather(self.last_city)
        else:
            messagebox.showinfo("No City", "Search for a city first.")

    def _save_favorite(self):
        if not self.last_city:
            messagebox.showinfo("No City", "Search for a city first.")
            return
        saved = save_favorite(self.last_city)
        if saved:
            messagebox.showinfo("Saved!", f"'{self.last_city}' added to favorites!")
            self._refresh_fav_buttons()
        else:
            messagebox.showinfo("Already Saved", f"'{self.last_city}' is already in favorites.")

    def _refresh_fav_buttons(self):
        for w in self.fav_frame_inner.winfo_children():
            w.destroy()
        for city in load_favorites():
            c = city
            tk.Button(self.fav_frame_inner, text=c, font=FONT_SMALL,
                      bg="#3a3a5e", fg=WHITE, relief="flat", padx=8, pady=2,
                      cursor="hand2", command=lambda x=c: self._load_favorite(x)
                      ).pack(side="left", padx=3)

    def _load_favorite(self, city):
        self.search_var.set(city)
        self.last_city = city
        self._fetch_weather(city)

    def _fetch_weather(self, city):
        self.status_var.set(f"🔍 Fetching weather for {city}...")
        thread = threading.Thread(target=self._fetch_thread, args=(city,), daemon=True)
        thread.start()

    def _fetch_thread(self, city):
        try:
            location = get_coordinates(city)
            if not location:
                self.after(0, lambda: self.status_var.set(f"❌ City '{city}' not found."))
                return
            raw = get_weather(location["lat"], location["lon"], location["timezone"])
            current, forecast = parse_weather(raw)
            self.after(0, lambda: self._update_ui(location, current, forecast))
        except Exception as e:
            self.after(0, lambda: self.status_var.set(f"❌ Error: {e}"))

    # ── UI Update ─────────────────────────────────────────────────────────────

    def _update_ui(self, location, current, forecast):
        # Current card
        self.lbl_city.config(text=f"{location['name']}, {location['country']}")
        self.lbl_temp.config(text=f"{current['temp']}°C")
        self.lbl_feels.config(text=f"Feels like {current['feels_like']}°C")
        self.lbl_icon.config(text=current["icon"])
        self.lbl_desc.config(text=current["desc"])

        self.stat_labels["humidity"].config(text=f"{current['humidity']}%")
        self.stat_labels["wind"].config(text=f"{current['wind']} km/h")
        self.stat_labels["precip"].config(text=f"{current['precip']} mm")
        self.stat_labels["pressure"].config(text=f"{current['pressure']} hPa")

        self.lbl_updated.config(text=f"Last updated: {datetime.now().strftime('%H:%M:%S')}")
        self.status_var.set(f"✅ Showing weather for {location['name']}, {location['country']}")

        # Forecast cards
        for i, day in enumerate(forecast):
            card = self.forecast_cards[i]
            date_obj = datetime.strptime(day["date"], "%Y-%m-%d")
            card["date"].config(text=date_obj.strftime("%a %b %d"))
            card["icon"].config(text=day["icon"])
            card["desc"].config(text=day["desc"])
            card["max"].config(text=f"▲ {day['max']}°C")
            card["min"].config(text=f"▼ {day['min']}°C")
            card["precip"].config(text=f"🌧 {day['precip']} mm")
            card["sunrise"].config(text=f"🌅 {day['sunrise']}")
            card["sunset"].config(text=f"🌇 {day['sunset']}")


if __name__ == "__main__":
    app = WeatherApp()
    app.mainloop()