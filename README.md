# Horayra AI Nutrition

A local prototype that extends Horayra's "Get to Know Your Pet" form. You describe your cat and get a daily feeding plan, a suitable Horayra food, and answers about the products with their sources. It works in Arabic (right to left, default) and English.

Everything runs on your own computer with free tools. No paid API, no cloud AI, no API keys.

## Run it

You need Windows, Python 3.11, Node.js 22 or newer, and [Ollama](https://ollama.com). The models take about 2.5 GB and the packages about 1.5 GB.

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

```powershell
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1
```

Then open http://127.0.0.1:3000. The API reference is at http://127.0.0.1:8000/docs.

The setup script creates `.env` from `.env.example` if you don't have one, installs packages inside this folder, downloads the two models and builds the search index. Packages and caches stay in this project. Models go wherever your Ollama keeps them.

If packages go missing, stop the app and run setup again. It only adds what is missing.

The first start after a change prepares the website, which takes about a minute. While editing the website, add `-Watch` to reload on every change. That uses memory the AI needs, so leave it off for demos.

### Manual start

In one terminal, from `backend`:

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another, from `frontend`, for the faster production version:

```powershell
npm run build
```

```powershell
npm run start
```

After you edit `backend/data`, rebuild the index from `backend`, then restart the API:

```powershell
.venv\Scripts\python.exe scripts\ingest.py
```

## What it does

| Feature | How it works |
|---|---|
| Cat profiles | Stored in a local SQLite file |
| Feeding plan | Fixed formulas, no AI. See [plan numbers](#plan-numbers) |
| Ask Horayra | Finds passages in `backend/data`, then the model answers from them. Sources are listed by code, not by the model |
| Product comparison | Built by code from the catalogue, because the model got numbers wrong |
| Product search | Compares meaning, across both languages. Falls back to keywords when Ollama is off |
| Recommendation | An agent reads the profile, searches, and picks. Code limits it to foods suitable for that cat |
| Email | Saves the message to `backend/storage/outbox` by default. Nothing is sent until you set up SMTP |

Profiles, plans, products and email keep working when Ollama is off.

### Plan numbers

Resting calories = 70 x weight^0.75, multiplied by 1.2 (sterilized), 1.4 (not sterilized) or 2.5 (kitten). These come from the Merck Veterinary Manual, as does the ±30% range shown with every plan. Grams = calories divided by the food's calories per kg.

Two parts are assumptions of this prototype and are labelled that way: the ±10% for activity, and the number of meals a day. There is no gram amount for nursing mothers or for kittens under 2 months.

**Have a vet or nutritionist approve the formulas before real customers use this.** Read [docs/DATA_NOTES.md](docs/DATA_NOTES.md) first: some of Horayra's published figures contradict each other, including the calorie figure every plan depends on.

### AI limits

- Questions about symptoms, illness or medicine get a fixed "please see a vet" reply. The check is a word list, so unusual wording can slip past it.
- Generated sentences containing a number that isn't in the sources are removed. This doesn't catch every mistake: a small model can still word something badly.
- The model never writes about amounts. It once wrote a daily total as "per meal", so that text is now fixed.
- The default model makes mistakes in Arabic. Arabic plan explanations and recommendation reasons therefore use fixed text and Horayra's descriptions. The Arabic assistant does use the model. Change this with `AI_TEXT_LOCALES`.

### Speed

Measured on an i5-8265U laptop with 8 GB RAM and no GPU:

| Step | Time |
|---|---|
| Loading the AI after starting the app | about 80 seconds. The window prints `AI ready` |
| A new assistant question | 11 to 57 seconds |
| A repeated question, a comparison, the switching guide, a medical question | about a second |
| A recommendation | one to three minutes |

Answers are saved in the local database and reused until the data, prompts or models change. Close heavy programs, especially browsers with many tabs: the AI needs about 3 GB of memory.

## Settings

All settings are in `.env`; each is explained in [.env.example](.env.example). Only the servers read them. The browser talks to the Next.js server, which passes requests to the API.

**Model licence:** `qwen2.5:3b` has its own Qwen licence, not Apache 2.0. Check it before any commercial use, or set `LLM_MODEL` to `qwen2.5:1.5b` or `qwen2.5:7b`, which are Apache 2.0.

## Tests

From `backend`. The first command needs no AI and takes a few seconds. The second uses the real models and takes about five minutes.

```powershell
.venv\Scripts\python.exe -m pytest
```

```powershell
.venv\Scripts\python.exe -m pytest -m ollama
```

From `frontend`: `npm run typecheck`, `npm run lint`, `npm run build`.

## Folders

```
backend/app/nutrition   formulas and their sources
backend/app/catalog     product data access and suitability rules
backend/app/ai          assistant, search, agent, safety checks
backend/app/emailing    outbox and SMTP
backend/data            products and knowledge texts, with sources
backend/storage         your local database, index and outbox (not in git)
frontend/app            pages, and the proxy to the API
frontend/messages       Arabic and English interface text
docs                    data notes and integration guide
```

## Before going online

There is no login: anyone who can open the app can see and change every profile. It listens only on this computer for that reason. [docs/INTEGRATION.md](docs/INTEGRATION.md) lists what to add first and how to connect it to horayra.life.

The logo, photos and texts belong to Horayra and were downloaded from horayra.life. The font is Alexandria (open licence), because the website's own font is commercial.

## Screenshots

![Home Page](Home.jpeg)

![My Cats](MyCats.jpeg)

![Tell us about your cat](tellus.jpeg)

![Nutrition Plan](Plan.jpeg)

![Ask Horayra](Ask.jpeg)
