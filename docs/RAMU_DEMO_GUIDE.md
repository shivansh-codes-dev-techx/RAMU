# RAMU MVP Demonstration Guide

This guide is for a controlled local demo. Do not claim end-to-end success for components without observed runtime output.

## Preconditions

- Backend is running and `/health` is available.
- An approved AI provider/model is configured through `AI_PROVIDER`, `AI_API_BASE_URL`, `AI_API_KEY` and `AI_MODEL_NAME`.
- Frontend is running.
- Do not demonstrate wheat chemical doses or unverified historical recommendations.

## Demo sequence

1. Open the frontend and show backend status.
2. Open the RAMU chat.
3. Send: "नमस्ते".
4. Send: "उत्तर प्रदेश में गेहूं की बुवाई के लिए मुझे स्रोत-आधारित सामान्य जानकारी दीजिए."
5. Send an out-of-scope question and verify the agriculture-domain response.
6. Send a request with insufficient location/crop context and verify clarification behavior.
7. Stop/unavailable provider and verify that the UI displays an error rather than unsupported success.

## Safety checks

- State that answers require a verified source and can vary by region and season.
- Do not convert OCR or advisory chemical text into farmer-facing instructions.
- If retrieved evidence is absent, expect a no-evidence response.
- Do not present historical 2024-25 or 2022-23 wheat guidance as current 2026-27 guidance.

## Not yet safe for a completion claim

- Live weather and mandi features if no verified source/API and observed output exist.
- Voice features if microphone/STT/TTS runtime behavior is not demonstrated.
- Crop recommendation, crop health and agent flows if not tested end-to-end.
- RAG wheat ingestion until the source audit and RAG plan are approved.
