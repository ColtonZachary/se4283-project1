# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project

**Synthetic Image Dataset Generation System** (SE 4283, Project 1). A modular Python system that turns event records into synthetic AI-generated images, stores them with metadata, and lets users browse and validate the resulting dataset. The full spec is in [requirements_spec.md](requirements_spec.md) (IEEE 830 SRS). Treat it as the source of truth for requirements.

## Commands

```powershell
pip install -r requirements.txt   # pytest, huggingface_hub, Pillow, PySide6
python gui.py                     # start the GUI
python main.py                    # terminal prototype: pick an event + group A/B/C
python dataset_validator.py       # check the dataset (--fix converts images to RGB PNG)
python -m pytest                  # run all tests (from repo root)
python -m pytest tests/test_prompt_builder.py   # single file
```

Run commands from the repo root: `main.py` loads `data/events.json` by relative path, and tests import top-level modules directly.

## Architecture (current state)

The pipeline is: `EventRepository` → `EventManager` → `GeneratorFactory` → `Group{A,B,C}Generator` → `PromptBuilder`.

| File | Role |
|---|---|
| [data_access.py](data_access.py) | `EventRepository`: reads events from JSON |
| [event_manager.py](event_manager.py) | `EventManager`: get and validate events (required: `event_id, name, description, location, date` (YYYY-MM-DD), `time`; optional `context` object used by Groups B/C) |
| [config.py](config.py) + [config.json](config.json) | Loads model names/settings; reads API token from env or `.env` (see `.env.example`) |
| [logging_setup.py](logging_setup.py) | Error log at `logs/errors.log`: timestamp, component, description |
| [ai_client.py](ai_client.py) | `AIClient` interface + `HuggingFaceClient` (`generate_image` → PNG bytes, `generate_text`, `analyze_image`); `call_with_retry` does 1 attempt + 3 retries |
| [prompt_builder.py](prompt_builder.py) | `PromptBuilder`: Group A prompt, LLM requests for B (write prompt) and C (analyze image, revise prompt), template fallback, LLM output cleanup |
| [image_generator.py](image_generator.py) | `GenerationResult` + Group A/B/C generators. A: template prompt → image. B: LLM prompt → image. C: B → vision feedback → LLM revision → second image (one cycle) |
| [dataset_store.py](dataset_store.py) | `DatasetStore`: saves images as RGB PNG in `data/images/` plus records in `data/metadata.json` (all-or-nothing), and reads/filters records. Paths are set in `config.json` |
| [dataset_validator.py](dataset_validator.py) | `DatasetValidator`: checks records, event links, and image files; read-only unless `fix=True` / `--fix`, which converts images to RGB PNG |
| [generator_factory.py](generator_factory.py) | Maps `"A"/"B"/"C"` to a generator class; raises `ValueError` otherwise |
| [main.py](main.py) | CLI entry point |
| [gui.py](gui.py) + [frontend/](frontend/) | PySide6 GUI styled after Windows 7 Aero. `aero.py`: look and shared widgets. `controller.py`: all GUI logic that needs no Qt. `tasks.py`: background work (never run AI calls or validation on the GUI thread). `app.py`: main window |
| [backend/](backend/) | Empty stub |
| [data/](data/) | `events.json` sample events. `images/` and `metadata.json` are the generated dataset: gitignored and local to each machine |
| [tests/](tests/) | pytest suites, one per component |

**Prototype status:** generators take an `AIClient` and return a `GenerationResult` (image bytes, prompt, and for Group C also `initial_prompt`, `initial_image`, `feedback`). All prompt and LLM-request wording lives in `PromptBuilder`. `main.py` saves results through `DatasetStore`. The GUI (`gui.py`) covers the whole workflow; `main.py` is the older terminal version. GUI tests run offscreen. Tests must never hit the network: use a fake `AIClient` (see `tests/test_image_generator.py`) or inject a fake `inference_client` (see `tests/test_ai_client.py`). Image storage, dataset browsing/filtering, and validation are not implemented yet.

## Requirements to keep in mind (from the SRS)

- **Event fields (spec §3.2.1):** event ID, description, location, date, approximate time. Weather, season, lighting, and similar details belong in the event's `context` object, not at the top level.
- **Group A:** prompt from basic event info only, with no context.
- **Group B:** event + verified context (weather, season, landmarks, lighting) → LLM writes a detailed prompt → image model.
- **Group C:** run Group B, have a multimodal model critique the image against the event/context, revise the prompt, and regenerate. **Exactly one** feedback cycle. Store the initial image, feedback, revised prompt, and final image.
- **Dataset management:** every image is linked to an event ID, its group, prompt, filename, and metadata. Users can browse and filter.
- **Validation:** check that image and metadata files exist and are correctly linked to event IDs, and normalize all images to a common format (PNG) before storing.
- **Reliability:** retry failed or timed-out external AI calls up to **3 times**, then report the error. A failed generation must never corrupt stored images or metadata. Log every error with a timestamp, component, and description.
- **Availability:** browsing, filtering, and validation must still work offline on stored data.
- **Performance targets:** request sent within 2 s; A/B image within 60 s; C within 3 min; browse/filter 1,000 images within 3 s; validate 1,000 images within 1 min. The UI must stay responsive during generation.
- **UI:** a GUI to load, view, and select events, generate images, view images with metadata, and filter, with clear status and error messages.

## Conventions and constraints

- Keep components modular and separate (event management, prompt generation, AI model access, image generation/storage, dataset validation/browsing). Each should be replaceable without touching the others.
- Put AI model settings (model name, endpoint) in **config files**, not hard-coded values.
- **Never commit API keys or credentials.** Load them from `.env` (already gitignored) or environment variables. Hugging Face is the planned free API.
- Generated content must respect the AI providers' terms, rate limits, and safeguards, and be appropriate for all ages.
- Add or update pytest tests in `tests/` for every component change.
- **Don't commit the generated dataset** (`data/images/`, `data/metadata.json`). Share the final dataset as a zip on a GitHub Release.
- Don't commit `__pycache__/`, `.pytest_cache/`, or generated test output (`pytest-output.txt`, `pytest-results.xml`).

## Open issues (SRS Appendix A)

- Performance targets still need to be confirmed against the chosen AI services.
- The source of verified contextual information for Groups B and C is still undecided.
- The normalized image format and resolution are still to be defined.
