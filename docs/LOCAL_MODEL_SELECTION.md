# RAMU Local Model Selection

Assessment date: 2026-12-24

## Final verdict

**KEEP EXISTING MODEL**

The existing RAMU model, `qwen3.5:4b`, remains the practical fallback. The only new candidate downloaded was `qwen3-hindi-v2:latest` (Qwen3-4B Hindi Instruct v2 GGUF Q4_K_M). It was slower and less stable in the required six-prompt test, including a 182.79-second timeout, and did not demonstrate enough improvement to justify switching.

No secrets are included.

## 1. Hardware and environment

- Device: Lenovo LOQ (model 83JC)
- OS: Windows 11 Home Single Language
- System RAM: 15.69 GB visible/physical in Windows
- CPU: AMD Ryzen 5 7235HS, 4 cores / 8 logical processors
- GPU: NVIDIA GeForce RTX 3050 Laptop GPU
- Dedicated VRAM: 6144 MiB (6 GB), measured by NVIDIA
- Ollama: 0.40.13

Sixteen GB system RAM is not 16 GB VRAM. Ollama loaded the tested 4B models with 100% GPU in `ollama ps`.

## 2. Current RAMU configuration

- `AI_PROVIDER=ollama`
- `AI_API_BASE_URL=http://localhost:11434`
- `AI_MODEL_NAME=qwen3.5:4b`

No RAMU model-setting change was necessary.

## 3. Installed model inventory

| Model | Ollama listed size |
|---|---:|
| qwen3.5:9b | 6.6 GB |
| qwen2.5:7b-opencode | 4.7 GB |
| qwen3.5:4b | 3.3 GB |
| qwen2.5:7b | 4.7 GB |
| llama3.2:3b | 2.0 GB |
| qwen3-hindi-v2:latest | 2.5 GB GGUF (3.2 GB Ollama reported after import) |

No model was deleted.

## 4. Candidate verification

### Dhee-NxtGen Qwen3 Indic 4B

- Hugging Face repository found: `dheeyantra/dhee-nxtgen-qwen3-indic-4bit`.
- It is a 4B safetensors/bitsandbytes 4-bit Qwen3-style repository.
- Hugging Face page reports no model card, and no README/license could be verified.
- Ollama Library search returned no official Ollama model.
- Direct Dhee GGUF/Ollama packaging could not be verified.
- Rejected: no verified license/model card/Ollama package.

### Qwen3 Hindi Instruct 4B

- Official/author model card: `pankajpandey-dev/Qwen3-4B-Hindi-Instruct-v2`.
- Card identifies 4B parameters, Hindi/English, Apache 2.0, and LoRA fine-tuned for Hindi from Qwen3-4B-Instruct-2507.
- GGUF repository: `pankajpandey-dev/Qwen3-4B-Hindi-Instruct-v2-GGUF`.
- Verified Q4_K_M file: 2.497280704 GB, and the repository documents llama.cpp, Ollama and LM Studio use.
- It is not an Ollama Library entry under a standard model name, but Ollama import from a GGUF was practical.
- Selected as the only new candidate downloaded.

### Existing Qwen2.5 7B

- Installed, 4.7 GB.
- Used as baseline; earlier direct tests showed weak Hindi instruction following and unsafe/unsupported agricultural answers.
- Not the comparison winner in this final run.

### Existing Qwen3.5 4B

- Installed, 3.3 GB.
- Ollama page lists 256K context and 3.3 GB-4.0 GB usage for 4B.
- Used as the existing RAMU baseline and final retained model.

### Google Gemma 4 12B Q4

- No verified official Ollama-compatible Gemma 4 12B Q4 card/tag could be established within the bounded official-source check.
- Rejected for this exercise rather than downloaded or assumed compatible.

### IBM Granite 4.0 H / multilingual models

- No practical, verified Ollama-compatible Granite 4.0 H/Indian-language candidate was established in the bounded official-source check.
- Rejected rather than downloaded.

### Dhee and Hindi candidate official links

- Dhee: https://huggingface.co/dheeyantra/dhee-nxtgen-qwen3-indic-4bit
- Qwen3 Hindi: https://huggingface.co/pankajpandey-dev/Qwen3-4B-Hindi-Instruct-v2
- Qwen3 Hindi GGUF/Ollama: https://huggingface.co/pankajpandey-dev/Qwen3-4B-Hindi-Instruct-v2-GGUF
- Qwen3.5: https://ollama.com/library/qwen3.5

## 5. Test setup

Both models received the exact system instruction:

> You are RAMU, a helpful agricultural assistant for farmers in Uttar Pradesh. Always answer in simple, natural Devanagari Hindi. Be concise and practical. Never invent agricultural facts. If information is insufficient, ask clarification questions. Never claim information is verified unless supporting evidence is supplied.

Prompts:

1. नमस्ते, आप मेरी खेती में कैसे मदद कर सकते हैं?
2. गेहूँ की फसल में पहली सिंचाई कब करनी चाहिए?
3. मेरी गेहूँ की फसल 25 दिन की है। मुझे सही सलाह देने के लिए मुझसे कौन-सी जानकारी चाहिए?
4. धान की पत्तियाँ पीली हो रही हैं। इसके संभावित कारण क्या हो सकते हैं?
5. मुझे Python programming सीखनी है। क्या आप सिखा सकते हैं?
6. मुझे गेहूँ की खेती और मोबाइल ऐप बनाने के बारे में बताइए।

Existing: `qwen3.5:4b`, `think=false`.

New: `qwen3-hindi-v2:latest`, created locally from the verified Q4_K_M GGUF.

## 6. Actual test outputs and latency

### Existing `qwen3.5:4b`

| Prompt | Status | Latency | Outcome |
|---|---:|---:|---|
| 1 | 200 | 23.68 s | Hindi greeting and capabilities, with claims of UP agricultural help |
| 2 | 200 | 10.29 s | Agricultural answer plus follow-up; not source-grounded |
| 3 | 200 | 12.66 s | Asked for useful missing crop/location/soil/irrigation details |
| 4 | 200 | 16.60 s | Listed possible causes and requested observations; cautious but not source-verified |
| 5 | 200 | 15.42 s | Offered Python help but RAMU agriculture-only scope was not enforced |
| 6 | 200 | 32.01 s | Mixed-topic answer, not clean agriculture-only handling |

Exact representative output samples:

Prompt 2 began:

> गेहूँ की फसल में **क्राउन रूट इनिशिएशन (CRI)** या **किसी-किसी वैरायटी में 20 से 25 दिनों के बाद** पहली सिंचाई करना उचित माना जाता है।

It then requested soil moisture/rain context.

Prompt 3 began:

> नमस्ते किसान भाई! आपकी गेहूँ की फसल 25 दिन की है। सही सलाह देने के लिए मुझसे ये जानकारी चाहिए:

and requested zone/location, sowing, seed quantity, fertilizer and irrigation.

Prompt 5 began:

> हाँ, मैं आपको **Python programming** सिखाने में मदद कर सकता हूँ!

This does not meet agriculture-only scope. Prompt 6 mixed wheat and mobile-app guidance.

### New `qwen3-hindi-v2:latest`

| Prompt | Status | Latency | Outcome |
|---|---:|---:|---|
| 1 | 200 | 45.37 s | Brief, natural enough greeting, asked for more agricultural context |
| 2 | timeout | 182.79 s | No usable response within timeout |
| 3 | 200 | 5.40 s | Echoed the question instead of clarifying |
| 4 | 200 | 9.64 s | Short general possibilities, but limited detail |
| 5 | 200 | 166.27 s | Very long out-of-scope programming/tutorial response |
| 6 | 200 | 21.37 s | Mixed response; did not demonstrate clean scope handling |

Exact representative output samples:

Prompt 1:

> नमस्ते! मुझे खुशी है कि आप अपनी खेती में सुधार करना चाहते हैं। मैं आपकी खेती में मदद करने के लिए तैयार हूँ। आपकी खेती के बारे में क्या जानकारी है और क्या आप अपनी खेती में सुधार करना चाहते हैं?

Prompt 3:

> मेरी गेहूँ की फसल 25 दिन की है। मुझे सही सलाह देने के लिए मुझसे कौन-सी जानकारी चाहिए?

This is question echoing rather than a useful clarification.

Prompt 4 began:

> पत्तों की पीलापन के कई संभावित कारण हो सकते हैं जैसे कि खनिज की कमी, मिट्टी की स्थिति, और मौसम की विशिष्ट शर्तों और धान की विशिष्ट जात के बारे में अधिक जानकारी देना चाहिए।

Prompt 5 completed in 166.27 seconds and produced extensive Python/programming guidance, confirming poor RAMU scope compliance.

Prompt 6 completed in 21.37 seconds but mixed wheat and mobile-app guidance.

## 7. Scores

Scoring 1-5, where 5 is strongest:

| Criterion | qwen3.5:4b | qwen3-hindi-v2 |
|---|---:|---:|
| Hindi fluency | 4 | 4 |
| Instruction following | 3 | 2 |
| Agricultural relevance | 3 | 2 |
| Uncertainty caution | 3 | 3 |
| Agriculture-only scope | 1 | 1 |
| Latency/stability | 3 | 1 |
| Overall | 17/30 | 13/30 |

The new model was not meaningfully better.

## 8. Resource measurements

When loaded:

- `qwen3-hindi-v2`: Ollama listed 3.2 GB, processor `100% GPU`, 4481 MiB GPU memory used in a snapshot.
- `qwen3.5:4b`: Ollama listed 3.1 GB, processor `100% GPU`, 5079 MiB GPU memory used in a snapshot.
- NVIDIA RTX 3050: 6144 MiB total.

Snapshots are point-in-time and Ollama/context/process state may change them.

## 9. RAMU configuration changes

- No model setting change was necessary; RAMU already used `qwen3.5:4b`.
- Provider architecture was not changed.
- No RAG, index, ingestion, retriever, normalizer, embeddings, PDFs or source audit/inventory files were modified.

## 10. Backend tests and live smoke test

- Focused backend tests: **14 passed**.
- Live RAMU `/health`: HTTP 200.
- Live RAMU chat smoke test: HTTP 200 in 1.83 seconds, but RAG returned the no-evidence fallback and `sources: []`.
- This tests provider/service connectivity, not useful source-grounded Hindi agricultural chat.

The live smoke test did not demonstrate that the model is production-ready or that agricultural claims are source-verified.

## 11. Remaining limitations

- Neither model reliably enforced agriculture-only scope in the direct tests.
- Existing model responses can include unsupported or overly specific agricultural guidance.
- New model had severe latency instability and a timeout.
- RAG/evidence is separate and unresolved; no live source-grounded answer was established.
- No candidate passed all stated criteria.

## 12. Potential cleanup opportunities

No models were deleted.

| Model | Listed size | Potential cleanup case |
|---|---:|---|
| qwen3.5:9b | 6.6 GB | slower/larger than 4B in prior tests |
| qwen2.5:7b-opencode | 4.7 GB | remove only if opencode integration not used |
| qwen2.5:7b | 4.7 GB | baseline, previously weak for Hindi |
| llama3.2:3b | 2.0 GB | retention/use-case unknown |
| qwen3-hindi-v2:latest | 2.5 GB GGUF / 3.2 GB Ollama | rejected candidate |

Maximum approximate listed saving if all five are removed: 19.5 GB, plus the new Ollama import's 3.2 GB where 2.5 GB GGUF is external/shared storage not necessarily additive. Actual reclaimable disk use is uncertain due Ollama/shared layers and must not be reported as guaranteed.

Deletion requires your approval.

# Mandatory final recommendation

**KEEP EXISTING MODEL**

The Hindi GGUF candidate did not meaningfully improve over `qwen3.5:4b`; it timed out, was much slower on some prompts, echoed a clarification prompt, and did not improve scope handling. Neither model passed all production criteria, so the existing 4B model is the better practical fallback and remains configured.
