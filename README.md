# TravelMate AI — Your Intelligent Travel Planning Agent

TravelMate AI is a Streamlit travel-planning chatbot powered by one CrewAI agent and Google Gemini. It can search travel information with Tavily, retrieve current conditions and forecasts from Open-Meteo, and create or revise itinerary drafts with a local Python tool.

## Features

- Chat-style interface with session-scoped short-term conversation memory.
- One real CrewAI `TravelPlannerAgent` using the native Gemini provider.
- Three real CrewAI tools:
  1. **Destination Search Tool** — Tavily web search with source URLs.
  2. **Weather Checker Tool** — Open-Meteo geocoding, current weather, and a forecast.
  3. **Itinerary Generator Tool** — Python-generated day plans and illustrative budget allocations.
- Actual tool execution records in the **Agent Activity / Tool Execution** panel.
- Weather, search-result, itinerary, budget, and map supporting cards.
- Gemini and Tavily credentials entered in password fields and kept in Streamlit's current session state only.
- No `.env` file, database, persistent memory, or credential file is required.

> **Travel and budget accuracy:** Itinerary cost allocations are estimates for planning, not live prices. The app does not book tickets or accommodation and does not verify booking availability. Confirm opening hours, access restrictions, local transport, and official travel guidance before departure.

## Files

All six files belong in the GitHub repository root:

```text
app.py
agent.py
tools.py
memory.py
requirements.txt
README.md
```

## Get API keys

### Google Gemini API key

1. Open [Google AI Studio](https://aistudio.google.com/app/apikey).
2. Sign in with your Google account.
3. Create an API key for a project.
4. Copy the key and paste it into the **Gemini API Key** password field in TravelMate AI.

Google's official guide: [Gemini API quickstart](https://ai.google.dev/gemini-api/docs/quickstart).

### Tavily API key

1. Open the [Tavily dashboard](https://app.tavily.com/).
2. Create an account or sign in.
3. Generate an API key from your dashboard.
4. Paste it into the **Tavily API Key** password field in TravelMate AI.

Tavily's official guide: [Python SDK quickstart](https://docs.tavily.com/sdk/python/quick-start).

Open-Meteo's forecast and geocoding endpoints used by the project do not require an API key for eligible non-commercial use. See [Open-Meteo documentation](https://open-meteo.com/en/docs).

## Run on Streamlit Community Cloud (browser-only)

No local Python installation or terminal is needed for the deployment workflow below.

### 1. Upload the six files to GitHub

1. Open [GitHub](https://github.com/) and sign in.
2. Create a new repository, for example `travelmate-ai`.
3. Open the empty repository and choose **Add file → Upload files**.
4. Extract `TravelMate_AI.zip` on your computer.
5. Select the six files inside the extracted folder. Upload the files themselves, not an enclosing project folder.
6. Confirm that `app.py`, `agent.py`, `tools.py`, `memory.py`, `requirements.txt`, and `README.md` are all visible at the repository root.
7. Add a commit message such as `Add TravelMate AI app` and select **Commit changes**.

### 2. Deploy on Streamlit Community Cloud

1. Open [Streamlit Community Cloud](https://share.streamlit.io/).
2. Sign in and select **Create app**.
3. Choose your GitHub repository and branch.
4. Set the main file path to `app.py`.
5. In **Advanced settings**, select **Python 3.12**.
6. Select **Deploy** and wait for the first build to finish.
7. Open the app URL. Enter your Gemini and Tavily API keys in the sidebar, select a Gemini model, and click **Connect & Validate APIs**.

Official guides: [Deploy an app](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [App dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies).

## Using the application

1. Connect and validate your Gemini key. Tavily is needed for live destination search; weather uses Open-Meteo and does not need a key.
2. Ask a travel question in the chat input. Example: `Plan a 3-day trip to Islamabad. My budget is 25,000 PKR. I like historical places and nature.`
3. Follow up naturally, for example: `Make the second day more relaxed` or `What will the weather be like?` The current conversation's messages are supplied to the agent on each turn.
4. Expand **Agent Activity / Tool Execution** to see which tools actually ran and their status.
5. Use **New Chat** to clear the current conversation and its short-term memory.

## Memory and privacy

- Short-term memory is stored in `st.session_state` for the active Streamlit browser session.
- Selecting **New Chat** clears the active conversation and its related activity.
- Long-term memory is not implemented or enabled. There is no MongoDB dependency and no local conversation database.
- API keys are entered into password-type Streamlit widgets and are used in memory for the current session. They are not written to project files, logs, or a database. Refreshing or ending the session may require entering them again.
- Do not paste credentials into chat messages or GitHub files.

## Technical notes

- CrewAI's native Google Gemini provider is configured as `LLM(model="gemini/<selected-model>", api_key=...)` with the `crewai[google-genai]` extra.
- Custom tools subclass `crewai.tools.BaseTool` and implement `_run`, following the CrewAI custom-tool interface.
- Tavily is accessed through its official `tavily-python` SDK.
- Weather and geocoding come from Open-Meteo. The map uses coordinates returned by its geocoding API; the application does not fabricate attraction coordinates.
- Streamlit Community Cloud installs Python packages from the root-level `requirements.txt`.

## Testing and limitations

The packaged source is syntax-checked and the ZIP contents are verified before delivery. A live Gemini/Tavily call requires the deployer's own API keys, and external provider credentials are not included in this project. Consequently, provider authentication, live search, live weather, and hosted Streamlit deployment must be verified after the keys are entered and the app is deployed.
