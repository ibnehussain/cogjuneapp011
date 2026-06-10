(() => {
  'use strict';

  // ── State ──────────────────────────────────────────────────────────
  const state = {
    useFahrenheit: false,
    currentData: null,
  };

  // ── DOM refs ───────────────────────────────────────────────────────
  const form          = document.getElementById('search-form');
  const cityInput     = document.getElementById('city-input');
  const unitToggle    = document.getElementById('unit-toggle');
  const loading       = document.getElementById('loading');
  const errorBox      = document.getElementById('error-message');
  const weatherCard   = document.getElementById('current-weather');
  const forecastSec   = document.getElementById('forecast-section');

  const elCityName    = document.getElementById('city-name');
  const elCondition   = document.getElementById('weather-condition');
  const elIcon        = document.getElementById('weather-icon');
  const elTemp        = document.getElementById('temperature');
  const elFeelsLike   = document.getElementById('feels-like');
  const elHumidity    = document.getElementById('humidity');
  const elWind        = document.getElementById('wind-speed');
  const elPressure    = document.getElementById('pressure');
  const elVisibility  = document.getElementById('visibility');
  const elForecast    = document.getElementById('forecast-cards');

  // ── Helpers ────────────────────────────────────────────────────────
  function show(el)  { el.classList.remove('hidden'); }
  function hide(el)  { el.classList.add('hidden'); }

  function showError(msg) {
    errorBox.textContent = msg;
    show(errorBox);
  }

  function clearError() {
    errorBox.textContent = '';
    hide(errorBox);
  }

  function toF(c) { return ((c * 9) / 5 + 32).toFixed(1); }

  function tempDisplay(c) {
    return state.useFahrenheit
      ? `${toF(c)} °F`
      : `${c} °C`;
  }

  function iconUrl(code) {
    return `https://openweathermap.org/img/wn/${code}@2x.png`;
  }

  function sanitizeCity(raw) {
    // Strip everything except letters, spaces, hyphens, and apostrophes
    return raw.trim().replace(/[^a-zA-Z\s\-']/g, '').slice(0, 100);
  }

  // ── Render current weather ─────────────────────────────────────────
  function renderWeather(data) {
    elCityName.textContent   = `${data.city}, ${data.country}`;
    elCondition.textContent  = data.condition;
    elTemp.textContent       = tempDisplay(data.temp_c);
    elFeelsLike.textContent  = tempDisplay(data.feels_like_c);
    elHumidity.textContent   = `${data.humidity} %`;
    elWind.textContent       = `${data.wind_kph} km/h`;
    elPressure.textContent   = `${data.pressure} hPa`;
    elVisibility.textContent = `${data.visibility_km} km`;

    elIcon.src = iconUrl(data.icon);
    elIcon.alt = data.condition;

    show(weatherCard);
  }

  // ── Render 5-day forecast ──────────────────────────────────────────
  function renderForecast(days) {
    elForecast.innerHTML = days.map(day => {
      const date = new Date(day.date);
      const label = date.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
      return `
        <div class="forecast-card">
          <span class="f-day">${label}</span>
          <img src="${iconUrl(day.icon)}" alt="${day.condition}" />
          <span class="f-high">${tempDisplay(day.high_c)}</span>
          <span class="f-low">${tempDisplay(day.low_c)}</span>
          <span class="f-condition">${day.condition}</span>
        </div>`;
    }).join('');

    show(forecastSec);
  }

  // ── Fetch /weather ─────────────────────────────────────────────────
  async function fetchWeather(city) {
    const params = new URLSearchParams({ city });
    const res = await fetch(`/weather?${params}`);

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || `Server error (${res.status})`);
    }

    return res.json();
  }

  // ── Fetch /forecast ────────────────────────────────────────────────
  async function fetchForecast(city) {
    const params = new URLSearchParams({ city });
    const res = await fetch(`/forecast?${params}`);

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || `Server error (${res.status})`);
    }

    return res.json();
  }

  // ── Main search handler ────────────────────────────────────────────
  async function handleSearch(event) {
    event.preventDefault();

    const raw  = cityInput.value;
    const city = sanitizeCity(raw);

    if (!city) {
      showError('Please enter a valid city name.');
      return;
    }

    clearError();
    hide(weatherCard);
    hide(forecastSec);
    show(loading);

    try {
      // Fire both requests in parallel
      const [weatherData, forecastData] = await Promise.all([
        fetchWeather(city),
        fetchForecast(city),
      ]);

      state.currentData = { weather: weatherData, forecast: forecastData.forecast };

      renderWeather(weatherData);
      renderForecast(forecastData.forecast);

      // Persist last successful city
      localStorage.setItem('lastCity', city);

    } catch (err) {
      showError(err.message || 'Could not fetch weather data. Please try again.');
    } finally {
      hide(loading);
    }
  }

  // ── Unit toggle ────────────────────────────────────────────────────
  function handleUnitToggle() {
    state.useFahrenheit = unitToggle.checked;

    // Re-render with stored data if available — no extra API call needed
    if (state.currentData) {
      renderWeather(state.currentData.weather);
      renderForecast(state.currentData.forecast);
    }
  }

  // ── Restore last city on page load ────────────────────────────────
  function restoreLastCity() {
    const last = localStorage.getItem('lastCity');
    if (last) {
      cityInput.value = last;
      form.requestSubmit();   // triggers handleSearch with the saved city
    }
  }

  // ── Init ───────────────────────────────────────────────────────────
  form.addEventListener('submit', handleSearch);
  unitToggle.addEventListener('change', handleUnitToggle);
  restoreLastCity();

})();
