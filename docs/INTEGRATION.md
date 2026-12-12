# Integration guide

## Connect it to horayra.life

1. **Link or subdomain (simplest).** Host the app at an address such as `nutrition.horayra.life` and link to it from the "Get to Know Your Pet" page. `/ar` and `/en` open each language.
2. **Use only the API.** Keep the existing WordPress form and have the WordPress server call FastAPI: `POST /api/pets`, then `POST /api/pets/{id}/plans`. Call it from the server, not the visitor's browser. The existing form must also ask for **weight**, which the calculation needs.

Add the production host name to `TrustedHostMiddleware` in `backend/app/main.py`, or the API will refuse requests.

## Swap a part

| Part | Where | What to do |
|---|---|---|
| Product data | `backend/app/catalog/repository.py` | Write a class with `all()` and `get()`, for example for WooCommerce, and return it from `get_catalog()`. Keep the status and source of each value |
| AI model | `.env` | Change `LLM_MODEL`, pull it in Ollama, run `pytest -m ollama` |
| AI provider | `backend/app/ai/llm.py` | `get_llm()` and `get_embedder()` return LlamaIndex objects. The agent needs a model that supports tool calling. `require_ollama()` is the online check |
| Embedding model | `.env` | Change `EMBED_MODEL`, run `scripts/ingest.py`, then retune `RAG_MIN_SCORE` |
| Email | `.env` | Set `EMAIL_MODE=smtp` and the `SMTP_*` values. Other services: add a sender in `backend/app/emailing/sender.py` |
| Formulas | `backend/app/nutrition/constants.py` | Every number has a source. Update the hand-calculated tests too |
| Knowledge | `backend/data/knowledge/{ar,en}` | Add a Markdown file with `title`, `source_url` and `status`, then run `scripts/ingest.py` |
| Database | `backend/app/db.py` | SQLModel also supports PostgreSQL. Add migrations (Alembic) first |
| Look and text | `frontend/app/globals.css`, `frontend/messages` | Colours are defined once at the top of the CSS |

## Main endpoints

| Request | Result |
|---|---|
| `GET /api/health` | API, models and index status |
| `GET POST /api/pets`, `GET PUT DELETE /api/pets/{id}` | Profiles |
| `GET /api/products`, `GET /api/products/search?q=` | Products and search |
| `GET /api/pets/{id}/products` | Foods suitable for this cat |
| `POST GET /api/pets/{id}/plans` | Calculate and list plans |
| `POST /api/plans/{id}/explanation`, `POST /api/plans/{id}/email` | Explain or email a plan |
| `POST /api/assistant`, `POST /api/pets/{id}/recommendation` | Streamed replies (server-sent events) |

Full request formats are at http://127.0.0.1:8000/docs while the API runs.

## Before real customers use it

- **Login and ownership.** Add an owner to each pet and check it on every `/api/pets` and `/api/plans` route. Without this, any visitor can read any profile by its number.
- **Email abuse.** Anyone could send mail to any address. Require login and a verified address before turning on SMTP.
- **Rate limits.** The model handles one request at a time, so a few visitors would queue for minutes. Use a GPU server and add limits.
- **Privacy.** Profiles can hold an email address. Publish a notice, set how long data is kept, and check Saudi data protection rules (PDPL).
- **Expert review.** Have a vet approve the formulas, the medical-question filter and the wording.
- **Data.** Resolve the list in [DATA_NOTES.md](DATA_NOTES.md).
- **Licence.** Check the licence of the model you deploy.
