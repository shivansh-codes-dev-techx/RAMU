# Gemini setup for RAMU

RAMU supports Google Gemini through the existing backend provider abstraction. The configured model code is `gemini-3.5-flash-lite`, which is the stable Gemini 3.5 Flash-Lite model identifier listed by Google. See Google's [Gemini model list](https://ai.google.dev/gemini-api/docs/models/gemini) and [Gemini API getting-started guide](https://ai.google.dev/gemini-api/docs/get-started).

## Manual setup

Do not put the key in React or any `VITE_*` variable. Add these lines manually to:

`C:\Users\Shivansh Tiwari\OneDrive\Desktop\RAMU\.env`

```dotenv
AI_PROVIDER=gemini
GEMINI_API_KEY=YOUR_GOOGLE_AI_STUDIO_KEY
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_API_BASE_URL=https://generativelanguage.googleapis.com/v1beta
AI_TEMPERATURE=0.2
AI_TOP_P=0.9
```

Replace only `YOUR_GOOGLE_AI_STUDIO_KEY` manually. The repository does not contain a real key.

Create the key in Google AI Studio. Do not enable billing for this capstone setup. RAMU does not configure a paid-provider fallback. A Gemini 429 is returned as a friendly provider-quota error; it is not repeatedly retried.

## Start and verify

From the repository root:

```powershell
$env:PYTHONPATH="backend"
python -m uvicorn app.main:app --reload --port 8000
```

Start the frontend separately:

```powershell
cd frontend
npm run dev
```

To verify the selected provider without exposing the key, inspect backend logs for the provider/model fields after a chat request. The response should still contain RAMU's normal agricultural citations and session behavior. Do not print the `.env` file or authorization headers.

## Troubleshooting

- `403`: check that the key is valid and the Gemini API is enabled for the AI Studio project.
- `404`: check the exact model code `gemini-3.5-flash-lite` and the API base URL.
- `429`: the free-tier quota or rate limit was reached. Wait for the quota window; RAMU does not silently switch to a paid model.
- `503`: Gemini is temporarily unavailable. Retry later; RAMU makes at most one short temporary-service retry.
- Timeout: check network access to Google's API and retry after the service is available.

## Switch back to the local provider

To use the existing local setup again, change only the provider lines in `.env`, for example:

```dotenv
AI_PROVIDER=openai-compatible
AI_API_BASE_URL=http://localhost:20128/v1
AI_API_KEY=YOUR_EXISTING_LOCAL_KEY
AI_MODEL_NAME=auto/gemini
```

Restart the backend after changing provider settings. The local provider implementation and RAG/orchestrator architecture remain unchanged.
