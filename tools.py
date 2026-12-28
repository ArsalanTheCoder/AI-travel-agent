"""Real CrewAI tools used by TravelMate AI.

The tools keep small, structured execution records for the Streamlit UI. These
records describe tool inputs/results at a high level and never include API keys
or private model reasoning.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Optional, Type

import requests
from crewai.tools import BaseTool
from pydantic import BaseModel, Field


REQUEST_TIMEOUT = (8, 25)
OPEN_METEO_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
OPEN_METEO_FORECAST = "https://api.open-meteo.com/v1/forecast"


WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _record(
    activity_log: list[dict[str, Any]],
    tool_name: str,
    status: str,
    summary: str,
) -> None:
    activity_log.append(
        {
            "tool": tool_name,
            "status": status,
            "summary": summary,
            "time": _utc_now(),
        }
    )


def _safe_exception_message(exc: Exception, secret: str | None = None) -> str:
    """Produce a useful error without leaking a credential in exception text."""
    message = str(exc).replace("\n", " ").strip()
    if secret:
        message = message.replace(secret, "[redacted]")
    if len(message) > 240:
        message = message[:237] + "..."
    return f"{type(exc).__name__}: {message}" if message else type(exc).__name__


class DestinationSearchInput(BaseModel):
    query: str = Field(
        ...,
        description="What travel information to search for, such as attractions, historic sites, restaurants, or visitor guidance.",
    )
    location: str = Field(
        default="",
        description="Destination city, region, or country to focus the search on, if known.",
    )
    max_results: int = Field(
        default=5,
        ge=1,
        le=8,
        description="Maximum number of useful search results to return.",
    )


class DestinationSearchTool(BaseTool):
    name: str = "Destination Search Tool"
    description: str = (
        "Search the live web through Tavily for travel destinations, tourist attractions, "
        "historical places, restaurants, and practical visitor information. Returns concise "
        "summaries and source URLs. Use only when current or location-specific information is needed."
    )
    args_schema: Type[BaseModel] = DestinationSearchInput
    tavily_api_key: str = Field(default="", exclude=True, repr=False)
    activity_log: list[dict[str, Any]] = Field(default_factory=list, exclude=True, repr=False)
    structured_results: list[dict[str, Any]] = Field(default_factory=list, exclude=True, repr=False)

    def _run(self, query: str, location: str = "", max_results: int = 5) -> str:
        tool_name = "Destination Search Tool"
        if not self.tavily_api_key:
            _record(self.activity_log, tool_name, "skipped", "Tavily key is not configured; live destination search was not run.")
            return "Destination search is unavailable because the user has not connected a Tavily API key. Do not invent search results or source URLs."

        search_query = query.strip()
        if location.strip():
            search_query = f"{search_query} in {location.strip()}"
        if not search_query:
            _record(self.activity_log, tool_name, "failed", "No search query was supplied.")
            return "Search could not run because the query was empty."

        try:
            from tavily import TavilyClient

            client = TavilyClient(api_key=self.tavily_api_key)
            response = client.search(
                search_query,
                search_depth="basic",
                max_results=max(1, min(int(max_results), 8)),
                topic="general",
                include_answer=False,
            )
            raw_results = response.get("results", []) if isinstance(response, dict) else []
            results: list[dict[str, Any]] = []
            for item in raw_results[:max_results]:
                results.append(
                    {
                        "title": str(item.get("title") or "Untitled result")[:180],
                        "url": str(item.get("url") or ""),
                        "content": str(item.get("content") or "")[:900],
                        "score": item.get("score"),
                    }
                )

            if not results:
                _record(self.activity_log, tool_name, "completed", "Tavily returned no matching results.")
                return "Tavily search completed but returned no matching results. Try a broader query."

            self.structured_results.append(
                {
                    "type": "destination_search",
                    "created_at": _utc_now(),
                    "query": search_query,
                    "results": results,
                }
            )
            _record(self.activity_log, tool_name, "completed", f"CrewAI requested live search for '{search_query}'; Tavily returned {len(results)} result(s).")
            return json.dumps({"query": search_query, "results": results}, ensure_ascii=False)
        except Exception as exc:  # Network/provider errors should not crash the chat.
            safe_error = _safe_exception_message(exc, self.tavily_api_key)
            _record(self.activity_log, tool_name, "failed", f"Tavily request failed: {safe_error}")
            return f"Destination search failed. Error: {safe_error}. Do not fabricate sources or results."


class WeatherInput(BaseModel):
    city: str = Field(
        ...,
        description="City or destination name for which the latest weather and forecast are requested.",
    )
    forecast_days: int = Field(
        default=5,
        ge=1,
        le=7,
        description="Number of forecast days to retrieve, from 1 to 7.",
    )


class WeatherCheckerTool(BaseTool):
    name: str = "Weather Checker Tool"
    description: str = (
        "Retrieve current conditions and a short forecast using Open-Meteo's public geocoding "
        "and forecast APIs. Use when the user asks about destination weather or weather-aware planning. "
        "Returns the geocoded city coordinates only when Open-Meteo provides them."
    )
    args_schema: Type[BaseModel] = WeatherInput
    activity_log: list[dict[str, Any]] = Field(default_factory=list, exclude=True, repr=False)
    structured_results: list[dict[str, Any]] = Field(default_factory=list, exclude=True, repr=False)

    def _run(self, city: str, forecast_days: int = 5) -> str:
        tool_name = "Weather Checker Tool"
        city = city.strip()
        if not city:
            _record(self.activity_log, tool_name, "failed", "No destination city was supplied.")
            return "Weather lookup requires a city or destination name."

        try:
            geo_response = requests.get(
                OPEN_METEO_GEOCODING,
                params={"name": city, "count": 5, "language": "en", "format": "json"},
                timeout=REQUEST_TIMEOUT,
            )
            geo_response.raise_for_status()
            geo_results = geo_response.json().get("results") or []
            if not geo_results:
                _record(self.activity_log, tool_name, "completed", f"Open-Meteo could not geocode '{city}'.")
                return f"Open-Meteo could not find a location matching '{city}'. Ask for a more specific city or region."

            # Prefer an exact case-insensitive name match; otherwise use the first provider result.
            exact = [x for x in geo_results if str(x.get("name", "")).casefold() == city.casefold()]
            place = exact[0] if exact else geo_results[0]
            latitude = float(place["latitude"])
            longitude = float(place["longitude"])
            params = {
                "latitude": latitude,
                "longitude": longitude,
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,weather_code,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                "timezone": "auto",
                "forecast_days": max(1, min(int(forecast_days), 7)),
            }
            weather_response = requests.get(OPEN_METEO_FORECAST, params=params, timeout=REQUEST_TIMEOUT)
            weather_response.raise_for_status()
            payload = weather_response.json()
            current = payload.get("current") or {}
            daily = payload.get("daily") or {}
            current_code = current.get("weather_code")
            current_data = {
                "temperature_c": current.get("temperature_2m"),
                "feels_like_c": current.get("apparent_temperature"),
                "humidity_percent": current.get("relative_humidity_2m"),
                "wind_speed_kmh": current.get("wind_speed_10m"),
                "precipitation_mm": current.get("precipitation"),
                "condition": WEATHER_CODES.get(current_code, f"Weather code {current_code}"),
                "observed_at": current.get("time"),
            }
            forecast: list[dict[str, Any]] = []
            dates = daily.get("time", [])
            for index, date in enumerate(dates):
                code = (daily.get("weather_code") or [None] * len(dates))[index]
                forecast.append(
                    {
                        "date": date,
                        "condition": WEATHER_CODES.get(code, f"Weather code {code}"),
                        "high_c": (daily.get("temperature_2m_max") or [None] * len(dates))[index],
                        "low_c": (daily.get("temperature_2m_min") or [None] * len(dates))[index],
                        "precipitation_probability_percent": (daily.get("precipitation_probability_max") or [None] * len(dates))[index],
                    }
                )

            result = {
                "type": "weather",
                "created_at": _utc_now(),
                "location": {
                    "name": place.get("name", city),
                    "admin1": place.get("admin1"),
                    "country": place.get("country"),
                    "latitude": latitude,
                    "longitude": longitude,
                    "timezone": payload.get("timezone"),
                },
                "current": current_data,
                "forecast": forecast,
                "source": "Open-Meteo",
            }
            self.structured_results.append(result)
            location_text = ", ".join(part for part in [place.get("name"), place.get("admin1"), place.get("country")] if part)
            _record(self.activity_log, tool_name, "completed", f"CrewAI requested weather for {location_text}; Open-Meteo returned current conditions and {len(forecast)} forecast day(s).")
            return json.dumps(result, ensure_ascii=False)
        except requests.RequestException as exc:
            safe_error = _safe_exception_message(exc)
            _record(self.activity_log, tool_name, "failed", f"Open-Meteo request failed: {safe_error}")
            return f"Weather lookup failed because the Open-Meteo service could not be reached. Error: {safe_error}."
        except (KeyError, TypeError, ValueError) as exc:
            safe_error = _safe_exception_message(exc)
            _record(self.activity_log, tool_name, "failed", f"Weather data could not be interpreted: {safe_error}")
            return f"Weather data was returned in an unexpected format. Error: {safe_error}."


class ItineraryInput(BaseModel):
    destination: str = Field(..., description="Destination city, region, or country.")
    days: int = Field(default=3, ge=1, le=14, description="Trip duration in days, from 1 to 14.")
    interests: str = Field(default="general sightseeing", description="The traveler's interests and preferences.")
    budget_amount: Optional[float] = Field(default=None, ge=0, description="Total trip budget as a numeric amount, only if the user supplied one.")
    budget_currency: str = Field(default="PKR", description="Currency code supplied or clearly implied by the user, such as PKR, USD, or EUR.")
    travel_style: str = Field(default="balanced", description="Travel style, such as budget, balanced, relaxed, family, or adventure.")
    places_found: str = Field(default="", description="Names of places returned by Destination Search Tool, one per line. Do not invent search results.")
    existing_itinerary: str = Field(default="", description="Existing plan text when the user asks to modify a previous itinerary.")
    modification_request: str = Field(default="", description="Requested changes to an existing itinerary, if any.")


class ItineraryGeneratorTool(BaseTool):
    name: str = "Itinerary Generator Tool"
    description: str = (
        "Create or revise a structured multi-day itinerary in Python without an external API. "
        "It considers trip length, interests, budget, travel style, and any real places supplied "
        "from destination search. Clearly labels cost figures as rough estimates."
    )
    args_schema: Type[BaseModel] = ItineraryInput
    activity_log: list[dict[str, Any]] = Field(default_factory=list, exclude=True, repr=False)
    structured_results: list[dict[str, Any]] = Field(default_factory=list, exclude=True, repr=False)

    def _run(
        self,
        destination: str,
        days: int = 3,
        interests: str = "general sightseeing",
        budget_amount: Optional[float] = None,
        budget_currency: str = "PKR",
        travel_style: str = "balanced",
        places_found: str = "",
        existing_itinerary: str = "",
        modification_request: str = "",
    ) -> str:
        tool_name = "Itinerary Generator Tool"
        destination = destination.strip()
        if not destination:
            _record(self.activity_log, tool_name, "failed", "No destination was supplied.")
            return "An itinerary cannot be generated until a destination is provided."

        days = max(1, min(int(days), 14))
        currency = (budget_currency or "PKR").strip().upper()[:5]
        interest_text = interests.strip() or "general sightseeing"
        style = travel_style.strip() or "balanced"
        searched_places = [line.strip(" -*\t") for line in (places_found or "").splitlines() if line.strip()]
        # The generator does not fabricate named attractions. When there are no verified search
        # results, it uses flexible activity blocks and says that local places still need checking.
        day_plans: list[dict[str, Any]] = []
        for day in range(days):
            morning = searched_places[day * 3] if len(searched_places) > day * 3 else "Explore a well-known local area or attraction (confirm the exact venue first)"
            afternoon = searched_places[day * 3 + 1] if len(searched_places) > day * 3 + 1 else f"Choose an activity connected to: {interest_text}"
            evening = searched_places[day * 3 + 2] if len(searched_places) > day * 3 + 2 else "Enjoy a relaxed evening, local food, or a scenic walk"
            day_plans.append(
                {
                    "day": day + 1,
                    "morning": morning,
                    "afternoon": afternoon,
                    "evening": evening,
                }
            )

        # Preserve an earlier generated schedule when the agent supplies it, then apply
        # common explicit edits deterministically instead of merely acknowledging the request.
        modification_applied = ""
        if existing_itinerary.strip():
            parsed_days: dict[int, dict[str, str]] = {}
            active_day: int | None = None
            for raw_line in existing_itinerary.splitlines():
                day_match = re.match(r"^\s*#{1,4}\s*Day\s+(\d+)\b", raw_line, flags=re.IGNORECASE)
                if day_match:
                    active_day = int(day_match.group(1))
                    parsed_days.setdefault(active_day, {})
                    continue
                if active_day is None:
                    continue
                slot_match = re.match(
                    r"^\s*[-*]\s*\**(Morning|Afternoon|Evening)\**\s*:\**\s*(.+?)\s*$",
                    raw_line,
                    flags=re.IGNORECASE,
                )
                if slot_match:
                    parsed_days[active_day][slot_match.group(1).lower()] = slot_match.group(2).strip()

            if parsed_days:
                for plan in day_plans:
                    previous = parsed_days.get(plan["day"], {})
                    for slot in ("morning", "afternoon", "evening"):
                        if previous.get(slot):
                            plan[slot] = previous[slot]
                modification_text = modification_request.casefold()
                target_matches = re.findall(r"\bday\s+(\d+)\b", modification_text)
                target_numbers = {int(value) for value in target_matches if 1 <= int(value) <= days}
                targets = [plan for plan in day_plans if not target_numbers or plan["day"] in target_numbers]
                if any(word in modification_text for word in ("relaxed", "less busy", "slower", "more free time", "rest day")):
                    for plan in targets:
                        plan["afternoon"] = "Free time or an optional light activity; keep the pace relaxed."
                    modification_applied = "Applied a lighter pace to " + ", ".join(f"Day {p['day']}" for p in targets) + "."
                swap_match = re.search(r"(?:swap|switch|exchange)\s+day\s+(\d+)\s+(?:and|with)\s+day\s+(\d+)", modification_text)
                if swap_match:
                    first, second = int(swap_match.group(1)), int(swap_match.group(2))
                    by_day = {plan["day"]: plan for plan in day_plans}
                    if first in by_day and second in by_day:
                        for slot in ("morning", "afternoon", "evening"):
                            by_day[first][slot], by_day[second][slot] = by_day[second][slot], by_day[first][slot]
                        modification_applied = f"Swapped the activity schedules for Day {first} and Day {second}."
            elif modification_request.strip():
                modification_applied = "The earlier plan was included as context, but its day blocks could not be parsed reliably; this is a refreshed draft."

        lines = [
            f"# {days}-Day Travel Plan: {destination}",
            f"**Travel style:** {style.title()}  \n**Interests:** {interest_text}",
        ]
        if existing_itinerary.strip() and modification_request.strip():
            lines.append(f"**Revision requested:** {modification_request.strip()}")
            if modification_applied:
                lines.append(f"**Change applied:** {modification_applied}")
            else:
                lines.append("The existing plan was supplied as context while preparing this refreshed draft.")
        elif existing_itinerary.strip():
            lines.append("Existing itinerary context was supplied and considered while preparing this draft.")
        lines.append("")
        for day_plan in day_plans:
            lines.extend(
                [
                    f"## Day {day_plan['day']}",
                    f"- **Morning:** {day_plan['morning']}",
                    f"- **Afternoon:** {day_plan['afternoon']}",
                    f"- **Evening:** {day_plan['evening']}",
                    "",
                ]
            )

        budget_breakdown: dict[str, Any] | None = None
        if budget_amount is not None:
            total = max(0.0, float(budget_amount))
            allocation = {
                "Accommodation": 0.35,
                "Food": 0.25,
                "Local transport": 0.20,
                "Activities and entry fees": 0.15,
                "Contingency": 0.05,
            }
            budget_breakdown = {
                "currency": currency,
                "total": round(total, 2),
                "items": [
                    {"category": category, "estimated_amount": round(total * share, 2), "share_percent": int(share * 100)}
                    for category, share in allocation.items()
                ],
            }
            lines.extend([f"## Illustrative Budget Allocation ({currency})", f"**User-provided total budget:** {total:,.2f} {currency}"])
            for item in budget_breakdown["items"]:
                lines.append(f"- {item['category']}: approximately {item['estimated_amount']:,.2f} {currency} ({item['share_percent']}%)")
            lines.extend(
                [
                    "",
                    "> These are planning allocations only, not live prices or quotes. Actual costs vary by date, group size, transport, accommodation, and venue. No booking or availability has been checked.",
                ]
            )
        else:
            lines.extend(["## Budget", "No total budget was provided. Add one to receive a rough planning allocation."])

        if not searched_places:
            lines.extend(
                [
                    "",
                    "> No verified attraction list was supplied to the itinerary tool. The activity blocks are flexible placeholders, not confirmed venue recommendations. Use Destination Search to find real places and check opening hours, travel times, and access before departure.",
                ]
            )
        else:
            lines.extend(["", "> Place names above came from the supplied search results. Confirm current opening hours, ticket prices, and local travel times before visiting."])

        result = {
            "type": "itinerary",
            "created_at": _utc_now(),
            "destination": destination,
            "days": day_plans,
            "budget": budget_breakdown,
            "has_verified_search_places": bool(searched_places),
            "travel_style": style,
            "interests": interest_text,
        }
        self.structured_results.append(result)
        _record(self.activity_log, tool_name, "completed", f"CrewAI requested a {days}-day itinerary draft for {destination}; budget {'included' if budget_amount is not None else 'not supplied'}.")
        return "\n".join(lines)
