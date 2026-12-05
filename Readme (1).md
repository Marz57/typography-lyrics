# 🎬 Typography Lyrics

&lt;p align=&quot;center&quot;&gt;
  &lt;strong&gt;Turn lyrics into a cinematic 3D coding experience inside VS Code.&lt;/strong&gt;
  <br>

  A Python-based lyric visualizer featuring a full VS Code mockup interface, 7 programming languages &amp; themes, 3D perspective camera motion, and lightweight visual effects.
&lt;/p&gt;

&lt;p align=&quot;center&quot;&gt;
  &lt;img src=&quot;https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white&quot; /&gt;
  &lt;img src=&quot;https://img.shields.io/badge/Pygame-CE-green?style=for-the-badge&amp;logo=python&amp;logoColor=white&quot; /&gt;
  &lt;img src=&quot;https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey?style=for-the-badge&quot; /&gt;
&lt;/p&gt;

---

## ✨ Overview

**Typography Lyrics** (`cine.py`) transforms song lyrics into animated, syntax-highlighted code typed live inside a complete VS Code interface—complete with title bar, activity bar, Explorer sidebar, tabs, breadcrumbs, line numbers, git gutter, bracket pair colorizer, Error Lens diagnostics, autocomplete popups, minimap, integrated terminal, and status bar.

The camera stays locked dead-center on the text currently being typed while the entire VS Code interface tilts in 3D (leaning backward and alternating left/right), revealing the top of the editor and previously typed lines in crisp perspective.

---

## 🚀 Features

- **7 Languages & 7 VS Code Themes** – Automatically codifies lyrics into JavaScript, Rust, Haskell, SQL, Common Lisp, Elixir, or Assembly with matching VS Code UI themes.
- **Full VS Code Mockup** – Title bar, activity bar, Explorer file tree, tabs, breadcrumbs, git gutter, bracket pair colorizer, Error Lens, autocomplete suggestions, minimap, terminal progress, and status bar.
- **3D Perspective Motion Typography** – Smooth 3D backward lean (*pitch*) and alternating left/right tilt (*roll*) with the active typing cursor locked dead-center.
- **Lightweight & Smooth 60 FPS** – Fixed `1.8x` high-DPI UI caching, sub-character focus interpolation, smooth audio clock drift correction, VSync support, and zero heavy particle overhead.
- **Sharp Visual Effects** – Additive neon bloom/glow, mirrored text reflection, light streaks, vignette, CRT scanlines (Monokai), and glitch transitions (SQL & Assembly).
- **Flexible LRC Synchronization** – Supports line-level `[mm:ss.xx]`, word-level `<mm:ss.xx>`, literal code lines (`= code`), and automatic fallback timing.
- **Landscape & Portrait Support** – Switch between `16:9` landscape and `9:16` portrait (TikTok/Reels) via `-R`, or set any custom resolution with `--size`.
- **Audio Playback & Auto-Conversion** – Auto-detects audio files in the working/script directory and converts unsupported formats with FFmpeg when available.

---

## 🎨 Themes & Languages (`-T`)

| `-T` | Language | VS Code Theme |
| ---- | -------- | ------------- |
| `1` | JavaScript | Dark+ *(default)* |
| `2` | Rust | One Dark Pro |
| `3` | Haskell | Dracula |
| `4` | SQL | Monokai CRT |
| `5` | Common Lisp | Tokyo Night |
| `6` | Elixir | SynthWave '84 |
| `7` | Assembly | Gruvbox |

---

## 🛠️ Requirements

- Python 3.x
- `pygame` or `pygame-ce`
- FFmpeg *(optional, for automatic audio conversion)*

---

## 📦 Installation

```bash
git clone https://github.com/Marz57/typography-lyrics.git
cd typography-lyrics
pip install pygame
```

Or using Pygame Community Edition (recommended):

```bash
pip install pygame-ce
```

---

## ▶️ Usage

Run with auto-detected lyrics (`lirik.txt` / `lyrics.txt`) and audio in the current or script folder:

```bash
python3 cine.py
```

Run with a specific theme, lyrics file, music file, or portrait ratio:

```bash
python3 cine.py -T 6 -l lirik.txt -m musik.mp3
python3 cine.py -T 3 -R portrait
python3 cine.py -T 1 --size 1920x1080 --fullscreen
```

### CLI Arguments

| Argument | Description |
| -------- | ----------- |
| `-h`, `-H`, `--help` | Show all arguments and their descriptions |
| `-T 1-7`, `-typ 1-7`, `-type 1-7`, `--type 1-7`, `--typ 1-7` | Select programming language + VS Code theme `1-7` (default: `1`) |
| `-l PATH`, `--lyrics PATH` | Path to lyrics file (default: `lirik.txt` / `lyrics.txt`) |
| `-m PATH`, `--music PATH` | Path to audio file (default: auto-detected in folder) |
| `-o DETIK`, `--offset DETIK` | Shift lyric sync in seconds (`+` = faster/earlier) |
| `--no-loop` | Disable automatic looping (default: loops continuously) |
| `--fullscreen` | Start in fullscreen mode |
| `-R {landscape,portrait}`, `--ratio {landscape,portrait}` | Window aspect ratio: `landscape` (16:9) or `portrait` (9:16) |
| `--size WxH` | Custom window size, e.g., `1920x1080` |
| `--no-fx` | Disable all visual effects (`bloom`, `reflection`, `glitch`, `streaks`, `shake`) |

### Auto-Detection Order

When `-l` or `-m` is omitted, `cine.py` searches the **current working directory** first, then the **script directory**:
- **Lyrics**: `lirik.txt` → `lyrics.txt`
- **Audio** (`.mp3`, `.ogg`, `.wav`, `.flac`, `.m4a`, `.opus`): prioritizes files named `musik`, `music`, `lagu`, `song`, or `audio`, otherwise picks the first audio file alphabetically.

---

## 🎵 Customizing Lyrics (`lirik.txt`)

`cine.py` supports standard LRC timestamps per line, per word, or literal code lines:

```text
[00:12.50] aku masih mencintaimu
[00:16.00] <00:16.00>aku <00:16.40>masih <00:16.90>mencintaimu <00:17.80>
[00:20.00] = console.log("always");
```

- **Line timestamp**: `[mm:ss.xx] lyrics`
- **Word timestamp**: `<mm:ss.xx>word` for syllable/word-level typing sync
- **Literal code**: Prefix with `=` to render raw syntax-highlighted code instead of auto-codified lyrics
- **Untimed lines**: Lines without timestamps automatically follow 3 seconds after the previous line (or play at fixed typing speed if no timestamps exist at all)

---

## ⚙️ Configuration

You can adjust core constants directly at the top of `cine.py`:

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `WINDOW_SIZE` | `(1280, 720)` | Default landscape window size |
| `PORTRAIT_SIZE` | `(540, 960)` | Default portrait window size (`-R portrait`) |
| `FPS` | `60` | Target frame rate |
| `ZOOM_TYPE` | `4.0` | Base typing zoom level |
| `SUGGEST_MAX_CPS` | `12.0` | Max typing speed (chars/sec) to show autocomplete popup |
| `AUDIO_EXT` | `(".mp3", ".ogg", ".wav", ".flac", ".m4a", ".opus")` | Supported audio extensions |

### Visual Effects (`FX`)

```python
FX = {
    "glitch": True,
    "bloom": True,
    "streaks": True,
    "shake": True,
    "reflection": True,
}
```

Set any key to `False` (or pass `--no-fx`) to disable it.

---

## ⌨️ Keyboard Controls

| Key | Action |
| --- | ------ |
| `SPACE` | Pause / Resume |
| `R` | Restart playback |
| `F` | Toggle fullscreen |
| `[` / `]` | Shift sync offset `-0.1s` / `+0.1s` |
| `ESC` | Exit application |

---

## 📁 Project Structure

```text
typography-lyrics/
├── .gitignore
├── cine.py
├── lirik.txt
├── musik.mp3
└── README.md
```

---

## 👨‍💻 Author

**Official Marz57**

- GitHub: [@Marz57](https://github.com/Marz57)
- TikTok: [@marz.57](https://tiktok.com/@marz.57)

---

&lt;p align=&quot;center&quot;&gt;
  &lt;strong&gt;Made with Python, creativity, and a little bit of code.&lt;/strong&gt;
  <br>

  © Official Marz57
&lt;/p&gt;
