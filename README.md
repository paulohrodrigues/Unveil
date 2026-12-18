# Unveil

**English** · [Português (Brasil)](README.pt-BR.md)

Create narrated videos about software projects with Codex or Claude Code. Open your project and try this prompt.

> Make a 30-second introduction to this repository in Brazilian Portuguese. Show the problem it solves and walk through one example from the README.

The agent writes the script. Unveil narrates it in **Brazilian Portuguese**, animates the scenes, and saves a Full HD MP4 with a separate SRT subtitle file. When you supply a public GitHub URL, the closing scene includes a QR code linking to the repository.

## Installation

Unveil requires Linux x86-64, Git, curl, tar, sha256sum, Cairo, and system fonts. On Ubuntu, install the `libcairo2`, `fonts-lato`, and `fonts-dejavu-core` packages. Run the installer as a regular user.

```sh
curl -fsSL https://raw.githubusercontent.com/paulohrodrigues/Unveil/main/install.sh | sh
```

The installer uses uv to set up an isolated Python 3.12 environment, downloads the Faber voice, and registers the skill with the agents it detects. To select one agent, replace the final `sh` with `sh -s -- codex` or `sh -s -- claude`. To install both integrations from a local checkout, run `sh install.sh both` from the repository root.

Start a new session. Ask for a video in your own words or invoke the skill directly.

| Agent | Example |
| --- | --- |
| Codex | `$unveil Make an introductory video for this project.` |
| Claude Code | `/unveil Introduce https://github.com/pallets/click to Python developers.` |

If your shell cannot find `unveil`, add `~/.local/bin` to your PATH or run `~/.local/bin/unveil`.

## Command line

```sh
unveil doctor
unveil create https://github.com/pallets/click
unveil create .
unveil inspect .
```

Without an agent, `create` uses rules to draft a script from the project description and README. This mode downloads an English-to-Portuguese translation model on first use. The quality of the draft depends on the documentation.

Use a local directory for private projects. GitHub URLs use the public GitHub API and are subject to its rate limits.

Each video gets its own folder under `~/Videos/Unveil/` containing the video, subtitles, script, audio, and previews. Set `--output` or `UNVEIL_OUTPUT` to choose another directory.

To revise a video, edit the scenes in `story.json` and run `unveil create . --script /path/to/story.json` from the project directory. See the [skill guide](src/unveil/skills/unveil/SKILL.md) for the scene format. Use `speech` for the subtitle text and the optional `pronunciation` field to adjust how the voice reads the line.

Unveil renders audio and video locally. Code scenes illustrate examples without running the project's code. When you use an agent, its privacy settings apply to the excerpts it reads. Unveil leaves publication to you. Review examples, sensitive information, and usage rights before sharing your video.

## Integrations

```sh
unveil setup codex
unveil setup claude
unveil setup both
unveil remove both
```

The installer places the skills in `~/.agents/skills/unveil` and `~/.claude/skills/unveil` (or `$CLAUDE_CONFIG_DIR/skills/unveil`). The `remove` command removes managed skills and keeps the CLI, models, and videos. Run the installer again to update.

## Development

```sh
uv sync --locked
uv run python -m unittest discover -s tests
uv run unveil --help
```

Unveil's source code is available under the [MIT License](LICENSE). Dependencies and models have their own terms. Before redistributing them, review [Piper](https://github.com/OHF-Voice/piper1-gpl), [Faber](https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/faber/medium), [Argos Translate](https://github.com/argosopentech/argos-translate), and [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg).
