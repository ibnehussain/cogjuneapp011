# Weather Dashboard App — Plan

## Functional Requirements

### Frontend (HTML + CSS + JavaScript)
1. Display current weather for a searched city (temperature, humidity, wind speed, weather condition)
2. Search bar to enter a city name and submit the query
3. Show a weather icon or visual indicator matching the condition (sunny, rainy, etc.)
4. Display a 5-day forecast summary
5. Show "feels like" temperature, pressure, and visibility
6. Toggle between Celsius and Fahrenheit
7. Show loading state while fetching data
8. Display error messages for invalid city names or failed requests
9. Persist last searched city (e.g., via `localStorage`)

### Backend (Flask)
1. `GET /weather?city=<name>` — fetch current weather from OpenWeatherMap
2. `GET /forecast?city=<name>` — fetch 5-day forecast data
3. Parse and transform API responses into a clean JSON structure for the frontend
4. Handle API key management server-side (never expose it to the client)
5. Return appropriate HTTP error codes (400 for bad input, 404 for city not found, 502 for upstream API failure)

---

## Non-Functional Requirements

- **Performance:** API responses within 2 seconds; cache repeated city lookups with TTL (~10 min)
- **Security:** API keys in `.env`, never hardcoded or sent to client; input sanitization; CORS restricted to expected origin
- **Usability:** Responsive layout (desktop + mobile); accessible contrast and font sizes; clear error messages
- **Reliability:** Graceful degradation if weather API is unavailable; validate city input before request
- **Maintainability:** Separate HTML/CSS/JS files; Flask routes in `app.py`; `.env.example` provided
- **Portability:** `requirements.txt` for dependencies; runnable with `flask run`

---

## User Stories

**US-1: Search Weather by City**
> As a user, I want to search for a city by name so that I can see the current weather conditions for that location.

- A search bar is visible on the dashboard
- Submitting a valid city name displays temperature, humidity, wind speed, and condition
- An error message is shown if the city is not found

---

**US-2: View 5-Day Forecast**
> As a user, I want to see a 5-day weather forecast so that I can plan my week accordingly.

- After searching a city, a forecast section displays the next 5 days
- Each day shows a date, weather icon, high/low temperature, and condition summary

---

**US-3: Switch Temperature Units**
> As a user, I want to toggle between Celsius and Fahrenheit so that I can view temperatures in my preferred unit.

- A toggle button is available on the dashboard
- All displayed temperatures update immediately without a new API call
- The selected unit persists if the user searches another city

---

**US-4: Remember Last Searched City**
> As a returning user, I want the app to remember my last searched city so that I don't have to re-enter it every time I open the app.

- On page load, the last searched city is automatically loaded and displayed
- The city name is stored in `localStorage`, not sent to any server
- The user can still search a different city at any time

---

## Architecture

```
Browser (Client)
├── HTML/CSS UI (index.html + style.css)
├── JavaScript (app.js)
└── localStorage (last city)
        |
        | GET /weather?city=London
        | GET /forecast?city=London
        v
Flask Backend (app.py)
├── Routes
├── In-Memory Cache (TTL ~10 min)
└── .env (API_KEY)
        |
        | cache miss → HTTP request
        v
OpenWeatherMap API
(api.openweathermap.org)
```

---

## Data Flow

1. User types city name and clicks Search
2. JS saves city to `localStorage`, shows loading spinner
3. JS sends `GET /weather?city=London` to Flask
4. Flask checks cache → on miss, calls OpenWeatherMap, stores result with TTL
5. Flask returns clean JSON to JS
6. JS sends `GET /forecast?city=London` → same cache/fetch flow
7. JS hides spinner and renders weather card + 5-day forecast

---

## JSON Contract

### `/weather` Response
```json
{
  "city": "London",
  "country": "GB",
  "temp_c": 18.4,
  "temp_f": 65.1,
  "feels_like_c": 17.1,
  "humidity": 72,
  "wind_kph": 14.4,
  "condition": "Partly Cloudy",
  "icon": "04d"
}
```

### `/forecast` Response
```json
{
  "city": "London",
  "forecast": [
    { "date": "2026-06-10", "high_c": 20, "low_c": 13, "condition": "Sunny", "icon": "01d" },
    { "date": "2026-06-11", "high_c": 17, "low_c": 11, "condition": "Rainy", "icon": "10d" }
  ]
}
```

### Error Response
```json
{ "error": "City not found", "code": 404 }
```

---

## Suggested File Structure

```
weather-dashboard/
├── app.py                  # Flask backend
├── .env                    # API key (gitignored)
├── .env.example            # Template for env vars
├── requirements.txt        # Python dependencies
└── static/
    ├── index.html
    ├── style.css
    └── app.js
```
