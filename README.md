# kokoro-sd

A speech-dispatcher output module backed by the [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) open-weight TTS model, bringing natural neural voices to Orca, `spd-say`, and any Linux application that speaks.

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)

## About

[Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) is a compact, Apache-2.0 licensed neural text-to-speech model by `hexgrad`. At 82 million parameters it runs comfortably on CPU yet produces output that is markedly more natural than the classic Linux TTS stack (`espeak-ng`, `festival`).

`kokoro-sd` wraps Kokoro into a single self-contained tool with two goals:

1. **Today** — a standalone command-line TTS utility. Pipe text into it or pass it on the command line and it speaks through your default audio device.
2. **Primary long-term goal** — a drop-in [speech-dispatcher](https://freebsoft.org/speechd) output module so screen readers (Orca), accessibility tools, and any `spd-say` client can use a modern neural voice system-wide, fully offline.

## Features

- Local, offline synthesis — no cloud, no API keys.
- 9 languages (American/British English, Spanish, French, Italian, Brazilian Portuguese, Hindi, Japanese, Mandarin Chinese).
- 17+ voices shipped with the Kokoro model.
- Runs on CPU out of the box; optional CUDA acceleration.
- Read text from `-t/--text`, `-i/--input-file`, or stdin.
- Speech-dispatcher `sd_generic` output module — use Kokoro from Orca, `spd-say`, and any SSIP client.

## Requirements

- Linux (only supported platform — speech-dispatcher is Linux-only, and the CLI is only tested there).
- Python **3.13** or newer.
- A working desktop audio stack (PulseAudio or PipeWire).
- [`espeak-ng`](https://github.com/espeak-ng/espeak-ng) installed system-wide. Kokoro's phonemizer (`misaki`) falls back to `espeak-ng` for some languages and unknown words.
  ```
  sudo apt install espeak-ng
  ```
- *(Optional)* A CUDA-capable GPU for faster synthesis. CPU is perfectly usable for interactive use.

On first run, Kokoro model weights (~330 MB) are downloaded from HuggingFace and cached under `~/.cache/huggingface`. No weights are bundled with this package.

## Installation

### With `uv` (recommended)

```
uv tool install kokoro-sd
```

This installs the `kokoro-sd` command into an isolated environment managed by [uv](https://docs.astral.sh/uv/).

### With `pipx`

```
pipx install kokoro-sd
```

### From source

```
git clone https://github.com/abbyssoul/kokoro-sd.git
cd kokoro-sd
uv sync
uv run kokoro-sd -t "Hello from source."
```

### Debian package

A `debian/` directory is included for building a `.deb` that bundles the CLI, all Python dependencies (including PyTorch), and the speech-dispatcher module config in a single installable package. The post-install hook registers the module with `speechd.conf` automatically; the pre-remove hook unregisters it cleanly.

Build it on a Debian Trixie or Ubuntu 25.04+ host:

```
sudo apt install build-essential debhelper uv python3.13 python3.13-venv
dpkg-buildpackage -us -uc -b
sudo apt install ../kokoro-sd_0.1.0-1_amd64.deb
```

The resulting package installs:

- `/opt/kokoro-sd/` — a self-contained uv-managed Python 3.13 virtualenv with kokoro-sd and every runtime dep.
- `/usr/bin/kokoro-sd` — symlink into the venv, usable like any other CLI.
- `/etc/speech-dispatcher/modules/kokoro-sd.conf` — the sd_generic module configuration.

**Caveats** (documented in full in [debian/README.source](debian/README.source)):

- The `.deb` is **~1 GB** because PyTorch is bundled whole. A thinner package mode that defers the Python install to `uv tool install` at first run is listed as future work.
- The build is **not reproducible** — `dpkg-buildpackage` runs `uv pip install` against live PyPI.
- Only `amd64` and `arm64` are declared; PyTorch wheels aren't reliably available on other architectures.
- Model weights (~330 MB) are still downloaded from HuggingFace on first use, per invoking user — they are not bundled in the `.deb`.

An official pre-built `.deb` on a PPA or GitHub Releases is tracked as future work.

## Usage — command line

Speak a one-liner:

```
kokoro-sd -t "Hello, world."
```

Pipe text from stdin:

```
echo "The quick brown fox jumps over the lazy dog." | kokoro-sd
```

Or run it interactively and end input with `Ctrl+D`:

```
kokoro-sd
```

### Options

| Flag                | Default     | Description                                                      |
| ------------------- | ----------- | ---------------------------------------------------------------- |
| `-t`, `--text`      | *(stdin)*   | Text to speak. If omitted, text is read from stdin.              |
| `-i`, `--input-file`| *(stdin)*   | Read text from a file instead of `--text`/stdin.                 |
| `-m`, `--voice`     | `af_heart`  | Voice identifier. See the [Kokoro voices list](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md). |
| `-l`, `--language`  | *(auto)*    | Language code. Defaults to the first character of `--voice`.     |
| `-s`, `--speed`     | `1.0`       | Speech speed multiplier (`0.5`..`1.5` is a sensible range).      |
| `--ssip-rate`       | *(unset)*   | Integer `-100..100` mapped linearly onto `--speed` `0.5..1.5`. Overrides `--speed`. Used by the speech-dispatcher module. |
| `--device`          | *(auto)*    | `cpu` or `cuda`. Autodetected if not set.                        |
| `--debug`           | *(off)*     | Enable DEBUG logging.                                            |

### Supported languages

| Code | Language                   |
| ---- | -------------------------- |
| `a`  | American English           |
| `b`  | British English            |
| `e`  | Spanish                    |
| `f`  | French                     |
| `h`  | Hindi                      |
| `i`  | Italian                    |
| `j`  | Japanese                   |
| `p`  | Brazilian Portuguese       |
| `z`  | Mandarin Chinese           |

Voice IDs begin with their language code (e.g. `af_heart` is an American-English voice, `bf_emma` is a British-English voice). If you pass a voice and language that don't match, `kokoro-sd` will warn but still try.

## Usage — speech-dispatcher module

`kokoro-sd` ships a [`sd_generic`](https://htmlpreview.github.io/?https://github.com/brailcom/speechd/blob/master/doc/speech-dispatcher.html) module configuration in [etc/speech-dispatcher/modules/kokoro-sd.conf](etc/speech-dispatcher/modules/kokoro-sd.conf). The config maps SSIP language codes (`en-US`, `en-GB`, `es`, `fr`, `it`, `pt-BR`, `hi`, `ja`, `zh`) and symbolic voice names (`MALE1`, `FEMALE1`, …) onto Kokoro voices, and forwards SSIP's rate parameter to the CLI via `--ssip-rate`.

### Install via the Debian package

If you installed the `.deb`, the module config and its registration in `speechd.conf` are handled for you. Skip to [Test it](#test-it).

### Manual install

1. Install `kokoro-sd` itself (via `uv tool install kokoro-sd`, `pipx`, or from source).
2. Copy the module config into speech-dispatcher's search path — either per-user or system-wide:
   ```
   # Per user (recommended for testing):
   mkdir -p ~/.config/speech-dispatcher/modules
   cp etc/speech-dispatcher/modules/kokoro-sd.conf \
       ~/.config/speech-dispatcher/modules/kokoro-sd.conf

   # Or system-wide:
   sudo cp etc/speech-dispatcher/modules/kokoro-sd.conf \
       /etc/speech-dispatcher/modules/kokoro-sd.conf
   ```
3. Register the module with speech-dispatcher. Add this line to your `speechd.conf` (either `~/.config/speech-dispatcher/speechd.conf` or `/etc/speech-dispatcher/speechd.conf`):
   ```
   AddModule "kokoro-sd" "sd_generic" "kokoro-sd.conf"
   ```
4. Restart speech-dispatcher (or kill any running `speech-dispatcher` process — `systemctl --user restart speech-dispatcher.service` on most setups).

### Test it

```
spd-say -o kokoro-sd "Hello from Kokoro."
```

Switch languages or voices on demand:

```
spd-say -o kokoro-sd -l en-GB                "A British English voice."
spd-say -o kokoro-sd -l en-US -y FEMALE2     "Another American female voice."
spd-say -o kokoro-sd -l es    "Hola, mundo."
```

### What the module config does

- **Rate** — `spd-say -r N` with `N` in `-100..100` is passed straight through to `kokoro-sd --ssip-rate N`, which clamps and maps onto the `0.5..1.5` speed multiplier.
- **Voices** — symbolic client picks (`MALE1`/`FEMALE1`/…) are mapped to real Kokoro voice IDs. The English voices are verified; voice IDs for the other languages are best-effort — verify them against [VOICES.md](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) if you hit an error.
- **Audio routing** — for now `kokoro-sd` plays audio itself (via `sounddevice`), so speech-dispatcher's own `AudioOutputMethod` setting does **not** apply. A future release will add a `--wav-stdout` mode so the conf can pipe into `$PLAY_COMMAND` like `mimic3-generic.conf` does.

### To make it your default output module

Edit your `speechd.conf` and set:

```
DefaultModule kokoro-sd
```

Then any `spd-say` call (and every Orca announcement, etc.) will go through Kokoro unless the client explicitly asks for another module.

## Model and licensing

- **This package** is licensed under the Apache License 2.0 — see [LICENSE](LICENSE).
- **The Kokoro-82M model** is independently licensed under Apache 2.0 by [hexgrad](https://huggingface.co/hexgrad). Weights are downloaded from HuggingFace on first run and are **not** redistributed by this package.

## Contributing

Issues and pull requests are welcome. Bug reports, voice/language test results (especially verifying the non-English `AddVoice` entries in [the module config](etc/speech-dispatcher/modules/kokoro-sd.conf) against real Kokoro voice IDs), and help with a `--wav-stdout` mode for proper `$PLAY_COMMAND` routing are especially appreciated.

## Acknowledgements

- [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) — the underlying TTS model.
- [speech-dispatcher](https://freebsoft.org/speechd) — the Linux speech-services daemon this project targets.
- [misaki](https://github.com/hexgrad/misaki) and [espeak-ng](https://github.com/espeak-ng/espeak-ng) — phonemization backends.
