<div align="center">

# 🧭 TravelMate AI
### Your Intelligent Travel Planning Assistant

**Plan smarter. Discover places. Travel with context.**

[![Live Demo](https://img.shields.io/badge/🚀_Live_Demo-Open_TravelMate-0B7A75?style=for-the-badge)](https://ai-travel-agent-prnbwxxdjavcpfx4qbcmlh.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![CrewAI](https://img.shields.io/badge/CrewAI-Agentic_AI-202020?style=flat-square)](https://www.crewai.com/)
[![Gemini](https://img.shields.io/badge/Google-Gemini-8E75B2?style=flat-square&logo=googlegemini&logoColor=white)](https://ai.google.dev/)

</div>

---

## ✨ Overview

**TravelMate AI** is a conversational travel-planning application built with **Streamlit, CrewAI, and Google Gemini**. Instead of relying only on a static chatbot response, it uses an AI agent that can select tools to search for destinations, retrieve weather information, and organize a day-by-day itinerary.

Ask for a destination, share your interests and budget, then refine the plan through follow-up messages. TravelMate keeps the current conversation in context so you can update your plan without repeating every detail.

> **Try the live app:** [ai-travel-agent-prnbwxxdjavcpfx4qbcmlh.streamlit.app](https://ai-travel-agent-prnbwxxdjavcpfx4qbcmlh.streamlit.app/)

## 🌍 What it can do

- **Conversational trip planning** — describe your destination, trip length, interests, and budget in natural language.
- **Destination discovery** — search for attractions, historical places, restaurants, and travel information with Tavily.
- **Weather lookup** — retrieve current conditions and an available seven-day forecast through Open-Meteo.
- **Itinerary generation** — organize selected places into morning, afternoon, and evening stops using a custom Python tool.
- **Interactive map** — display matched destination locations with Folium and OpenStreetMap data.
- **Budget estimate** — show an illustrative allocation across accommodation, food, transport, and activities.
- **Conversation context** — use recent messages and the current itinerary when responding to follow-up questions.
- **Optional preference memory** — connect MongoDB Atlas to save reusable travel preferences across sessions.

## 🧠 How the agent works

A user message is passed to a CrewAI agent powered by Gemini. The agent decides which tools are useful, receives their results, and creates a response for the chat interface.

```mermaid
flowchart TD
    U[User message] --> UI[Streamlit chat interface]
    UI --> CTX[Recent chat context]
    CTX --> AG[TravelPlannerAgent - CrewAI]
    AG <--> LLM[Google Gemini]
    AG --> DEC{Which tool is needed?}
    DEC -->|Find places| SEARCH[Tavily destination search]
    DEC -->|Check conditions| WEATHER[Open-Meteo weather]
    DEC -->|Build or update plan| ITIN[Python itinerary generator]
    SEARCH --> RESULTS[Tool results]
    WEATHER --> RESULTS
    ITIN --> RESULTS
    RESULTS --> AG
    AG --> RESP[Gemini-generated response]
    RESP --> UI
    UI -. optional saved preferences .-> DB[(MongoDB Atlas)]
```

### The three tools

| Tool | Technology | Responsibility |
|---|---|---|
| `destination_search` | Tavily API | Finds relevant travel information and returns source URLs. |
| `weather_checker` | Open-Meteo API | Looks up a city and retrieves current conditions plus a seven-day forecast. |
| `itinerary_generator` | Python | Structures selected attractions into a multi-day schedule and creates an estimated budget split. |

The itinerary tool also attempts to match places to coordinates using OpenStreetMap Nominatim. When coordinates are available, mapped stops are arranged using approximate straight-line proximity—not driving directions or road-route optimization.

## 🧩 Memory design

TravelMate supports two distinct memory layers:

| Memory | Implementation | Behaviour |
|---|---|---|
| **Short-term memory** | Streamlit session state | Uses recent conversation messages and the active itinerary during the current chat. **New Chat** clears this context. |
| **Long-term preference memory (optional)** | MongoDB Atlas | Stores reusable travel preferences against a user profile. It is not a full archive of every conversation. |

MongoDB is optional. The chatbot can be used without a database; persistent preferences are simply unavailable until MongoDB is connected and a profile is created.

## 🛠️ Technology stack

- **Python 3.12** — application and tool logic
- **Streamlit** — interactive chat UI and deployment
- **CrewAI** — agent orchestration and tool calling
- **Google Gemini** — language model for understanding requests and generating responses
- **Tavily** — web search for destination information
- **Open-Meteo** — weather and forecast data
- **Folium + Streamlit-Folium** — interactive maps
- **OpenStreetMap Nominatim** — place and coordinate lookup
- **MongoDB Atlas / PyMongo** — optional persistent preference storage

## 🗂️ Project structure

```text
TravelMate-AI/
├── app.py             # Streamlit UI, chat flow, API configuration
├── agent.py           # CrewAI TravelPlannerAgent and Gemini setup
├── tools.py           # Search, weather, and itinerary tools
├── memory.py          # Conversation context and optional MongoDB preferences
├── requirements.txt   # Python dependencies
└── README.md           # Project documentation
```

## 🚀 Run the live application

1. Open the [TravelMate AI live app](https://ai-travel-agent-prnbwxxdjavcpfx4qbcmlh.streamlit.app/).
2. Expand **API configuration** in the sidebar.
3. Enter a Gemini API key and a Tavily API key.
4. Click **Connect & Validate APIs**.
5. Start a conversation, for example:

   > Plan a three-day trip to Islamabad. I enjoy historical places and nature. My estimated budget is 25,000 PKR.

6. Refine the plan with follow-up prompts such as:

   > Replace the second day's afternoon stop with another historical attraction.

Open-Meteo does not require a key for eligible non-commercial use. MongoDB can be left blank if you only want current-chat memory.

### Get the API credentials

- **Gemini API key:** [Google AI Studio](https://aistudio.google.com/apikey)
- **Tavily API key:** [Tavily](https://app.tavily.com/)
- **MongoDB Atlas (optional):** [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)

API keys are entered in the application UI. Do not commit real credentials to a public repository or include them in screenshots.

## ☁️ Deployment

The app is designed for **Streamlit Community Cloud**. To deploy from your own GitHub repository:

1. Upload the six project files to the repository root (not just the ZIP archive).
2. Open [Streamlit Community Cloud](https://share.streamlit.io/) and connect the repository.
3. Select `app.py` as the main file.
4. Choose **Python 3.12** in Advanced settings.
5. Deploy the app, then enter your API keys in its sidebar.

No local database is required. Configure MongoDB only if you want persistent preference memory.

## ⚠️ Notes and limitations

- Travel information, search results, and forecasts depend on external services and may be unavailable or change.
- Itinerary schedules are suggestions, not reservations or confirmed opening-hour plans.
- Budget categories are illustrative allocations, not live quotations or verified costs.
- Map pins depend on place-name matching. Confirm locations before travelling.
- Proximity ordering uses approximate coordinates, not road distance, traffic, or live navigation.
- The optional profile/PIN flow is intended for a training demonstration and should not be treated as production-grade authentication.
- API validation and tool calls may consume provider quota or credits.

## 🎯 Project focus

This project is a practical demonstration of how an LLM-powered agent can combine **reasoning, tool selection, external APIs, Python functions, conversational context, and an interactive UI** in one deployable application.

---

<div align="center">

**Built as a hands-on Generative AI & Agentic AI project.**

[Open TravelMate AI](https://ai-travel-agent-prnbwxxdjavcpfx4qbcmlh.streamlit.app/) · [Google Gemini](https://ai.google.dev/) · [CrewAI](https://www.crewai.com/)

</div>
