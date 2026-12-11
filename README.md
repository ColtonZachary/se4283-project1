# Synthetic Image Dataset Generation System

A Python desktop app that turns event records (a tornado over a rural town, a flooded neighborhood, a wildfire) into AI-generated images, saves them with their metadata, and lets you browse and validate the resulting dataset.

Built by **Group 5** for **SE 4283 Software Engineering I** at the University of Central Oklahoma, Fall 2026.

## Why

Generative AI can produce realistic images of events that never happened. Without trusted provenance, such as reliable metadata or a digital signature, it is hard to tell whether an image really matches its claimed event, place and time. This project creates **controlled synthetic image datasets** that tools for verifying images can be developed and tested on.

## Features

- **Event management:** load events from JSON, see them in a list, and see why an invalid event can't be used.
- **Three ways to generate an image:** Groups A, B and C (see the table below).
- **Dataset storage:** every image is saved as an RGB PNG with a metadata record (event ID, group, prompt, file name, creation time). Group C also keeps the first image, the first prompt and the AI feedback. A save either completes fully or leaves the dataset unchanged.
- **Browsing:** thumbnails, event and group filters, text search and an image details view.
- **Validation:** checks that records are complete, linked to real events and not duplicated, and that each image exists, opens and is an RGB PNG. Problem images can be converted to PNG.
- **Reliability:** failed or timed-out AI calls are retried up to 3 times. Errors are logged with a timestamp, the component and a description. Browsing and validation work offline, and AI calls run in the background so the window stays responsive.

### Generation groups

| Group | Name | How it works |
|---|---|---|
| **A** | Basic | Template prompt from the event's description, location, date and time only → image model |
| **B** | Context-aware | Adds verified context (weather, season, lighting, environment). An LLM writes a detailed prompt → image model |
| **C** | Feedback-based | Runs Group B, then a vision model reviews the image against the event. The LLM revises the prompt and the image is generated again (exactly one feedback cycle) |

## Getting started

### Requirements

- Python 3.12 (other recent 3.x versions should work)
- A free [Hugging Face](https://huggingface.co/settings/tokens) access token (only needed to generate images)

### Install

```bash
git clone https://github.com/ColtonZachary/se4283-project1.git
cd se4283-project1
pip install -r requirements.txt
```

### Add your Hugging Face token

Copy `.env.example` to `.env` and put your token in it:

```
HF_TOKEN=hf_your_token_here
```

You can set an `HF_TOKEN` environment variable instead. `.env` is gitignored. **Never commit a real token.**

## Usage

Run every command from the repository root.

| Command | What it does |
|---|---|
| `python gui.py` | Starts the desktop app (recommended) |
| `python main.py` | Terminal version: pick an event and a group (A, B or C) |
| `python dataset_validator.py` | Checks the dataset and reports problems without changing anything |
| `python dataset_validator.py --fix` | Also converts images that aren't RGB PNG |
| `python -m pytest` | Runs the test suite |

### In the app

1. Pick an event from the list. Its details appear, and an event that can't be used shows the reason.
2. Choose **Group A, B or C** and generate. Each step's progress is shown. Group C shows both images and the feedback.
3. Open the dataset viewer to browse thumbnails, filter by event or group, search, and see each image's metadata.
4. Use the toolbar to load another events file, reload, validate the dataset or open the image folder.

## Event format

Events live in `data/events.json`:

```json
{
  "event_id": 1,
  "name": "Tornado",
  "description": "A tornado approaching a rural town.",
  "location": "Oklahoma",
  "date": "2026-05-14",
  "time": "Afternoon",
  "context": {
    "weather": "Stormy with dark supercell clouds",
    "season": "Spring",
    "lighting": "Dim, greenish storm light",
    "environment": "Flat farmland with scattered houses"
  }
}
```

- **Required:** `event_id`, `name`, `description`, `location`, `date` (in `YYYY-MM-DD` format), `time`
- **Optional:** `context`, which Groups B and C need

## Configuration

Model names and other settings are in `config.json`, not in the code:

| Setting | Default |
|---|---|
| Image generation | `black-forest-labs/FLUX.1-schnell` |
| Prompt writing (Groups B and C) | `meta-llama/Llama-3.1-8B-Instruct` |
| Image review (Group C) | `Qwen/Qwen2.5-VL-7B-Instruct` |
| Timeout / retries | 60 s, 3 retries, 2 s between them |
| Dataset paths | `data/images/`, `data/metadata.json` |
| Error log | `logs/errors.log` |

## Architecture

Each part is a separate component that can be replaced without touching the others:

```
User interface: gui.py (PySide6 GUI) or main.py (terminal)
│
├── Event management   EventRepository → EventManager
├── Image generation   GeneratorFactory → Group A/B/C generators → PromptBuilder
├── AI model access    AIClient → HuggingFaceClient (with retries)
├── Dataset            DatasetStore (images + metadata), DatasetValidator
└── Shared             config.json settings, logs/errors.log
```

## Project structure

```
├── gui.py                  # starts the desktop app
├── main.py                 # terminal version
├── config.json / config.py # model settings and token loading
├── data_access.py          # EventRepository: reads events from JSON
├── event_manager.py        # EventManager: gets and validates events
├── prompt_builder.py       # all prompt and LLM-request wording
├── image_generator.py      # Group A, B and C generators
├── generator_factory.py    # maps "A"/"B"/"C" to a generator
├── ai_client.py            # AIClient interface + Hugging Face client
├── dataset_store.py        # saves images and metadata, filters records
├── dataset_validator.py    # checks and fixes the dataset
├── logging_setup.py        # error log
├── frontend/               # PySide6 windows, widgets and background tasks
├── data/events.json        # sample events
├── tests/                  # pytest suites, one per component
└── requirements_spec.md    # Software Requirements Specification (IEEE 830)
```

## Testing

```bash
python -m pytest
```

The suite has 150 tests covering every component, including the GUI, which runs offscreen. AI services are replaced with fake clients, so the tests never call the network and need no token.

## The generated dataset

`data/images/` and `data/metadata.json` are generated locally and are **not committed to Git**: every run adds to `metadata.json`, and the images would make the repository very large. The final dataset is shared as a zip on a GitHub Release.

## Documentation

The full requirements are in [`requirements_spec.md`](requirements_spec.md).

## Team (Group 5)

| Member | Role |
|---|---|
| Beaux Dolf | Primary Facilitator |
| Aden Holton | Timekeeper |
| Colton Zachary | Minute Taker |
| Ren Kang Lee | Participant |

## Notes

Generated images are for education and research only. They must follow the course rules and the terms of use, rate limits and safeguards of the AI models used.
