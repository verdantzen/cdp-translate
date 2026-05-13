Since Deeplx hasn't seemed to be working lately and I've just bought a chinese visual novel on Steam despite not knowing chinese. I've decided to take matters into my own hands and automated the process using CDP after dissecting how Lunatranslator does it. While it seems to work, issues are bound to happen. I've left some comments on the code to help you navigate it, but I'm sure there's a lot to be desired. Bug fixes coming whenever I feel like it.

# Ren'Py Bulk Translator

An automated bulk translation pipeline designed for Ren'Py game scripts (`.rpy`). This tool leverages the Chrome DevTools Protocol (CDP) to drive the DeepL web interface directly, bypassing traditional API limits while maintaining high translation quality.

## Features

- **Automated DeepL Translation**: Uses CDP to automate the DeepL web interface.
- **Ren'Py Tag Parsing**: Safely extracts text from Ren'Py scripts while preserving UI elements, styling tags (`{color}`, `{i}`), and animations (`with sshake`).
- **Text Wrapping Utility**: Automatically wraps long translated sentences to prevent text overflow in the game UI, intelligently handling sentence boundaries and formatting tags.
- **Resilience & Rate Limit Bypassing**: Supports automated retries, resuming from interrupted states, and selective cookie clearing to manage DeepL rate limits.
- **Dictionary Generation**: Outputs a `.csv` dictionary mapping original text to the translated text for easy manual review.

## Requirements

- Python 3.14+
- A Chromium-based browser (Google Chrome or Microsoft Edge)
- `uv` (recommended) or standard `pip` for dependency management

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/renpy-translator.git
   cd renpy-translator
   ```

2. **Install dependencies:**
   This project uses `uv` for dependency management. If you don't have it, you can install the packages via `pip`.
   ```bash
   # Using uv
   uv sync

   # Or using pip
   pip install -r pyproject.toml
   ```

## Usage

### Basic Translation

Run the tool by pointing it to your target `.rpy` file:

```bash
cdp-translate path/to/script.rpy
```
*Note: Depending on your setup, you can also run `python src/main.py path/to/script.rpy`.*

1. The script will boot up a Chromium browser (Chrome or Edge).
2. It will pause to let you log in or configure your DeepL glossary settings manually.
3. Once ready, press `ENTER` in the terminal to start the automated bulk translation.
4. The translated file will be saved as `script_translated.rpy`.

### Text Wrapping

If your translated text overflows the text box in the game, you can run the built-in text wrapper:

```bash
cdp-translate path/to/script_translated.rpy --text-wrap 100
```

This will wrap any dialogue lines exceeding 100 characters into multiple lines (requiring the player to click to advance) while preserving styling tags and animations. The output is saved as `script_translated_wrapped.rpy`.

### Command Line Options

| Flag | Description |
|---|---|
| `input_file` | (Required) Path to the `.rpy` script file to be translated. |
| `--output`, `-o` | Optional output file path. Defaults to appending `_translated` to the input file. |
| `--chrome-path` | Explicit path to your Chrome/Edge executable. Auto-detected if omitted. |
| `--text-wrap MAX` | Run the text-wrapping utility instead of translating, splitting lines longer than `MAX` characters. |
| `--debug` | Enable verbose debug logging in the terminal. |
| `--cdp-debug` | Launch the browser and enter an interactive CDP REPL loop for testing new commands. |

## Handling DeepL Rate Limits

DeepL may occasionally block rapid automated requests. The script handles this by:
1. Retrying failed translations automatically.
2. Pausing and prompting the user to change their VPN/IP if the limit is persistent.
3. Optionally wiping tracking cookies (while preserving the safe `il` cookie) to reset session tracking.

## License

This project is open-source. Please ensure you comply with DeepL's terms of service when automating web interfaces.
