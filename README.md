Synthetic Image Dataset Creation Tool

A Python desktop program to connect event information reports (blizzard in small town‚ home flooding‚ forest fire) with image searches using artificial intelligence‚ store both images and information from information reports‚ and offer other features to help users view stored images․

Created by Group 5 for SE 4283 Software Engineering I at the University of Central Oklahoma in Fall 2026․

Why

Generative AI image models can produce plausible images of nonexistent events․ Other ways of verifying the authenticity of an image‚ including digital signatures and other metadata‚ may not be available to prove that the events‚ places‚ and times shown in an image match those described․ This project provides synthetic image datasets for research and testing purposes‚ including research and testing to verify image authenticity․

Features
Event management: import JSON events and display a list of events․ Show messages explaining why some JSON events cannot be imported․
Three ways to generate an image:
Group	Name	How it works
Basic template prompts using information from the event listing: location‚ date‚ and time ➜ image model suggestions
B	Contextual information	Additional verified details about the environment‚ including season and weather․ LLM is used to craft a prompt for an image-generating AI․
C	Feedback-guided	Provides instructions for creating Group B images; a different vision model compares Group B images to the event and gives feedback; the LLM modifies the instructions‚ and Group B images are created again (one feedback cycle)․
Dataset storage: Images in the dataset are saved as PNG files with RGB color data and other information‚ such as event ID and group assignment‚ user text prompts‚ and image file name and date data․ Extra data about user prompts and AI-generated responses to prompts is stored for Group C images․ Success or failure to store data has no impact on the dataset․
Browsing tools: Thumbnail images‚ search and filter options for events and organizations‚ full-text search‚ and an image information page․
Validation: Checks for missing and duplicate events in records and checks for the presence and color PNG format of images․ Color PNGs can be created from other images if necessary․
Reliability: AI calls that do not complete successfully will be retried up to 3 times․ Error messages containing a timestamp‚ component‚ and description will be logged․ Browsing and validation work offline․ AI calls can run in the background so that the browser window remains open and usable․
Getting started
Requirements
Python 3․12 (other recent 3․x versions should work as well)
Free Hugging Face API token (needed only to generate images)
Install
bash
git clone https://github․com/ColtonZachary/se4283-project1․git
cd se4283-project1
pip install -r requirements․txt
Add your Hugging Face token

Copy ․env․example to ․env and insert your token into that file:

HF_TOKEN=hf_your_token_here

You can supply an environment variable‚ HF_TOKEN․ The ․env file will be ignored by git․ Do not commit a token file containing actual credentials․

Usage

Run all commands from the root directory of the repository․

Command	What it does
python gui․py	Starts the desktop application (recommended)
python main․py	Terminal mode: enter event and team (A‚ B‚ or C)
python dataset_validator․py	Validates the dataset without making changes․	Validates the dataset without making changes․
python dataset_validator․py --fix	Converts other types of images to RGB PNGs in addition to fixing other errors․
python -m pytest	Tests the codebase
In the app
Choose an event from the list․ Details about the event you chose are shown․ Details that explain why you cannot choose other events are shown․
Select Group A‚ B‚ or C to generate․ Feedback on the generation process is provided for all three groups․ Group C provides both images and feedback on the generation process․
Open the dataset viewer to see image thumbnails‚ search and browse images by event or group‚ and get additional information about dataset images․
Use toolbar tools to open other events files‚ refresh‚ validate the dataset‚ or open the image folder․
Event format

Events are listed in data/events․json:

json
{
"event_id": 1‚
"name": "Tornado"‚
"description": "A tornado approaching a small town․"‚
"location": "Oklahoma"‚
"date": "2026-05-14"‚
"time": "Afternoon"‚
"context": {
"weather": "Stormy weather with dark supercell clouds"‚
"season": "Spring"‚
"lighting": "Dim‚ greenish storm light"‚
"environment": "Flat farm land with occasional dwellings"
}
}
Required information: event_id‚ name‚ description‚ location‚ date (format: YYYY-MM-DD)‚ time
Optional: background information for Groups B and C
Configuration

Model and configuration parameters are defined in an external config․json file‚ not in the code:

Setting	Default
Image generation	black-forest-labs/FLUX․1-schnell
Prompt comprehension (Groups B and C)	meta-llama/Llama-3․1-8B-Instruct
Image evaluation (Group C)	Qwen/Qwen2․5-VL-7B-Instruct
Timeout / retries	60-second timeout‚ 3 retries‚ 2-second interval between retries
Dataset paths	data/images/‚ data/metadata․json
Error log	logs/errors․log
Architecture

Each component is a separate component and can be repaired separately:

GUI (gui․py‚ frontend/)  ·  terminal program (main․py)
│
├── Event management   EventRepository → EventManager
├── Image generation   GeneratorFactory → A/B/C generators → PromptBuilder
├── Access to AI models    AIClient → HuggingFaceClient (with retry logic)
└── Dataset            DatasetStore (images and metadata) · DatasetValidator
config․json settings · error log
Project structure
├── gui․py                  # runs the desktop app
├── main․py                 # terminal version
├── config․json / config․py # Model and token configs
├── data_access․py          # EventRepository: read events from JSON file
├── event_manager․py        # EventManager: collects and validates events
├── prompt_builder․py       # all text used in prompts and LLM queries
├── image_generator․py      # Group A‚ B‚ and C generators
├── generator_factory․py    # maps "A"/"B"/"C" to a generator
├── ai_client․py            # AIClient interface and Hugging Face client implementation
├── dataset_store․py        # saves images and metadata‚ filters records
├── dataset_validator․py    # validate and fix the dataset
├── logging_setup․py        # error log
├── frontend/               # PySide6 windows‚ widgets‚ and background processes
├── data/events․json        # example events
├── tests/                  # pytest test cases for individual components
└── requirements_spec․md
Testing
bash
python -m pytest

The suite has 150 unit tests covering all components‚ including GUIs‚ that can be run without a display․ Mock clients are used instead of actual AI services in the tests‚ so no network connections or tokens are needed․

The generated dataset

data/images and data/metadata․json are stored locally and not under version control․ Additional data from new pipeline execution runs is added to metadata․json․ Data images are large files that would make Git operations inefficient․ The final dataset is provided in a zip file as a GitHub Release․

Documentation

The complete list of requirements can be found in requirements_spec․md․

Team (Group 5)
Member	Role
Beaux Dolf	Primary Facilitator
Aden Holton	Timekeeper
Colton Zachary	Minute Taker
Ren Kang Lee	Participant
Notes

Generated images are for educational and research use․ Use of generated images must follow course policies and other terms and conditions and safety practices related to the use of AI models․
