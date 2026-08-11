# Memento

**Memento — Your private AI memory for conversations.**

Memento records conversations, transcribes them locally, summarizes the conversation, extracts decisions and action items, generates a meeting report, and persists the results in a local SQLite database.

The goal is simple: **your meeting memory stays on your machine.**

## Features

* Local audio recording
* Local speech-to-text transcription with `faster-whisper`
* Local LLM processing through Ollama
* Conversation chunking for longer recordings
* Meeting summaries
* Decision extraction
* Action-item extraction
* Markdown meeting reports
* JSON metadata
* SQLite persistence
* Search across summaries, decisions, and action items
* List open action items
* View previous meetings
* Rich terminal output

## Requirements

Memento currently targets **macOS**.

The setup process uses:

* Python 3.12+
* `uv`
* FFmpeg
* Ollama
* An Ollama model

The default Ollama model is:

```text
qwen3:4b-instruct
```

You can choose a different model during setup.

## Installation

Clone the project and enter the project directory:

```bash
git clone <repository-url>
cd memento
```

Run the setup script:

```bash
./scripts/setup.sh
```

The setup process:

1. Checks that macOS is being used.
2. Checks for Homebrew.
3. Installs `uv` if it is missing.
4. Lets `uv` manage Python 3.12.
5. Creates the project-local `.venv`.
6. Installs the project dependencies.
7. Checks for FFmpeg and installs it when required.
8. Checks for Ollama.
9. Asks which Ollama model to use.
10. Uses `qwen3:4b-instruct` when no model is specified.
11. Starts Ollama when necessary.
12. Downloads the selected model when it is not already available.

The Python environment is managed by `uv` inside the project:

```text
.venv/
```

You do not need to manually activate the virtual environment for normal Memento commands.

## Configuration

Memento uses:

```text
config/settings.yaml
```

The Ollama configuration looks like:

```yaml
llm:
  provider: ollama
  host: http://127.0.0.1:11434
  model: qwen3:4b-instruct
  context_size: 8192
  temperature: 0.1
  max_tokens: 2048
```

The setup script asks for the model and updates the existing `llm.model` setting.

Other configuration values remain under your control in `config/settings.yaml`.

## Running Memento

Start a new recording:

```bash
memento
```

Memento will:

```text
Record
  ↓
Transcribe
  ↓
Save transcript
  ↓
Chunk conversation
  ↓
Summarize
  ↓
Extract meeting details
  ↓
Generate report
  ↓
Persist meeting
  ↓
Save metadata
```

The generated meeting output is also displayed directly in the terminal, so you do not need to open the generated report just to see the result.

## CLI Commands

### Start a meeting

```bash
memento
```

Records and processes a new meeting.

### List meetings

```bash
memento list
```

Lists previously recorded meetings, newest first.

### Show a meeting

```bash
memento show <meeting_id>
```

Displays the meeting details, summaries, decisions, and action items.

Example:

```bash
memento show meeting_2026-08-07_17-16-25
```

### Search

```bash
memento search "deployment"
```

Searches meeting summaries, decisions, and action items.

### Open tasks

```bash
memento tasks
```

Displays currently open action items.

### Latest meeting

```bash
memento latest
```

Displays the most recently recorded meeting.

## Data Storage

Memento stores application data locally.

The SQLite database is:

```text
data/memento.db
```

The database contains information for:

* meetings
* summaries
* decisions
* action items

The schema is created automatically by the existing schema manager.

Generated meeting files are stored with the meeting's output data.

## Privacy

Memento is designed around local processing.

Audio transcription uses local `faster-whisper` processing, while meeting analysis is performed through your locally running Ollama instance.

Your meeting content is therefore intended to remain on your machine rather than being sent to a hosted AI service.

## Ollama

Memento currently uses Ollama as its LLM provider.

The configured Ollama endpoint is:

```text
http://127.0.0.1:11434
```

The setup script checks whether Ollama is available and ensures that the selected model exists.

The default model is:

```text
qwen3:4b-instruct
```

You can select another model during setup.

## Development

The project uses `uv` for Python environment and dependency management.

Synchronize the development environment with:

```bash
uv sync
```

Run the application during development with:

```bash
uv run memento
```

Run Python through the project environment with:

```bash
uv run python
```

Development dependencies include:

* pytest
* ruff

## Project Structure

```text
memento/
├── config/
│   └── settings.yaml
│
├── data/
│   └── memento.db
│
├── scripts/
│   ├── setup.sh
│   └── setup.py
│
├── src/
│   └── memento/
│       ├── chunking/
│       ├── cli/
│       ├── config/
│       ├── extraction/
│       ├── metadata/
│       ├── models/
│       ├── ollama/
│       ├── persistence/
│       ├── pipeline/
│       ├── query/
│       ├── recorder/
│       ├── renderer/
│       ├── reporting/
│       ├── summarizer/
│       ├── synthesizer/
│       ├── transcription/
│       └── utils/
│
├── pyproject.toml
├── uv.lock
├── rec.sh
└── README.md
```

## Resetting the Database

If you need to start with a completely empty local database, remove:

```text
data/memento.db
```

The database schema will be recreated when Memento processes the next meeting.

**Warning:** deleting the database removes the persisted meeting records stored in it.

## Troubleshooting

### Ollama is not available

Check that Ollama is running:

```bash
ollama list
```

If it is not running, start Ollama and try again.

### The configured model is missing

Check the installed models:

```bash
ollama list
```

You can manually download the configured model with:

```bash
ollama pull qwen3:4b-instruct
```

Replace the model name if you selected a different model.

### FFmpeg is missing

Check:

```bash
ffmpeg -version
```

If required, install it with Homebrew:

```bash
brew install ffmpeg
```

### Re-run setup

The setup script is designed to be safe to run again:

```bash
./scripts/setup.sh
```

Existing dependencies and Ollama models are checked before installation/download operations are performed.

## Current CLI

```text
memento
memento list
memento show <meeting_id>
memento search "<query>"
memento tasks
memento latest
```

Memento is currently focused on **local meeting capture, memory, search, decisions, and action items**.
