# khmer-font

Joined Khmer in terminals that cannot join Khmer letters by themselves.

[![test](https://github.com/MuyleangIng/khmer-font/actions/workflows/test.yml/badge.svg)](https://github.com/MuyleangIng/khmer-font/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

![The same Khmer text in the same terminal engine: broken without khmer-font, joined and aligned with it](docs/before-after.png)

## How it works

![Programs keep normal Khmer Unicode, khmer-font joins each letter group, and the terminal draws pieces of one column](docs/how-it-works.png)

`khmer-font` runs your normal shell inside it. It is a converter: it swaps each Khmer
letter group for ready-made pieces, one terminal column wide, from a special font named
"Khmer Cells". It makes that font itself from any Khmer font you choose. Your files and
commands keep normal Khmer Unicode.

## Install

macOS and Linux:

```bash
curl -fsSL https://github.com/MuyleangIng/khmer-font/releases/latest/download/install.sh | sh
```

Windows, in PowerShell:

```powershell
irm https://github.com/MuyleangIng/khmer-font/releases/latest/download/install.ps1 | iex
```

Choose a font with the arrow keys, then restart your terminal. On a Mac, khmer-font can
restart it for you.
No administrator rights are needed. The download is checked before it runs.

## Use

| Command | What it does |
| --- | --- |
| `khmer-font` | open the menu |
| `khmer-font font [name]` | choose a font, with previews |
| `khmer-font list` | all fonts by name |
| `khmer-font search [text]` | search all Khmer fonts on Google Fonts |
| `khmer-font add FILE [BOLD]` | use your own TTF or OTF font |
| `khmer-font size [size]` | `small`, `normal` or `large` Khmer letters |
| `khmer-font preview [text]` | see the current font |
| `khmer-font on`, `off` | enable or disable automatic joining in supported terminals |
| `khmer-font run [command]` | join Khmer in this window only |
| `khmer-font copy` | repair Khmer text you copied with the mouse |
| `khmer-font decode` | repair text from a pipe or file: `khmer-font decode < copied.txt` |
| `khmer-font status` | show your choices |
| `khmer-font report` | what to send us when something is wrong; it sends nothing itself |
| `khmer-font update` | get the newest version |
| `khmer-font uninstall` | remove everything |
| `khmer-font licenses` | the licenses of the fonts inside |

30 Khmer fonts are inside the program, so choosing one is instant and needs no internet.
Popular ones such as Kantumruy Pro, Siemreap, Noto Sans Khmer and Khmer OS System come
first. Type to search:

![The font menu with a preview of each Khmer font](docs/fonts.png)

### Warp

Open the **+** menu and choose **Khmer Terminal**. This tab runs `khmer-font run`
after Warp finishes starting your shell. In an ordinary tab you can type
`khmer-font run` yourself. Type `exit` to return to Warp's original shell.

Warp needs your startup file to finish before the pane is ready. The shell
startup block skips Warp even with `khmer-font on`. The dedicated tab remains
available with `khmer-font off`.

If you installed Warp Stable later, open Warp once and run `khmer-font setup`
to add the tab. Run setup from another terminal if an older startup block
is preventing Warp from opening.

### Restart after changing the font or size

The last message shows the steps for the terminal you use:

![The message after choosing a font, with the steps to restart Terminal](docs/restart.png)

| Terminal | How |
| --- | --- |
| Every Mac terminal and editor | press Cmd+Q, then open it again |
| Windows Terminal | close all of its windows, then open it again |
| VS Code and similar editors | quit the whole editor, then open it again |
| Linux terminals | close all windows of the terminal, then open it again |
| tmux | `tmux kill-server`, then restart the terminal too |
| SSH | install khmer-font on the computer you sit at, and restart its terminal |

If you see boxes instead of letters, add the font `Khmer Cells` after your own font in the
terminal's settings. For kitty: `symbol_map U+100000-U+10FFFD Khmer Cells`.

### Closing a window

A terminal asks before it closes a window in which a program runs. khmer-font alone does not
cause that question. It still comes when something else is running, so no work is lost.

| Terminal | How |
| --- | --- |
| macOS Terminal | setup adds khmer-font to the programs it may close without asking. A small helper shows Terminal the name of the program that really runs, for the question and the title |
| GNOME Terminal, Xfce Terminal, Konsole | khmer-font steps behind your shell while you are at the prompt |
| kitty, Ghostty | khmer-font tells them when your shell waits at the prompt |
| WezTerm | add `'khmer-font'` to `skip_close_confirmation_for_processes_named` in its config |
| iTerm2, Alacritty, Windows Terminal | they do not ask about programs by default |

### What it changes

| System | Changes |
| --- | --- |
| macOS, Linux | your user font folder, a marked block in `.zshrc`, `.bash_profile`, `.bashrc` or `config.fish`, files in `~/.local/share/khmer-font` |
| Windows | your user fonts, your user PATH, a Windows Terminal add-on, files in `%LOCALAPPDATA%\khmer-font` |
| macOS Terminal | khmer-font and your shell are added to the programs it may close without asking; it still asks when something else runs |
| VS Code | the font is added to `terminal.integrated.fontFamily` |

The first version of every changed settings file is kept as `<file>.before-khmer-font`.
When Warp Stable's data folder exists, setup adds `tab_configs/khmer-terminal.toml`
there. It leaves an existing file alone. Uninstall removes the tab only if its
contents still match the generated file.

`khmer-font uninstall` undoes the installation.

### Copy real Khmer in kitty

[`extras/kitty/khmer_copy.py`](extras/kitty/khmer_copy.py) copies the selected text as normal
Khmer, so you can paste it anywhere without `khmer-font copy`. Put the file in
`~/.config/kitty/` and add this to `kitty.conf`:

```
map ctrl+shift+c kitten khmer_copy.py
```

With `copy_on_select` on, selecting alone still copies the pieces. Press the shortcut after you
select.

## Checked

| Where | Result |
| --- | --- |
| Apple Terminal, macOS 26 | works |
| VS Code's terminal engine (xterm.js 6) | works; the VS Code app itself is not checked |
| GNOME Terminal, Konsole, Xfce Terminal, kitty, Alacritty (Debian) | work without extra settings |
| xterm and the Linux text console | cannot use a second font; khmer-font stays off there |
| Shells: zsh, bash, fish | work |
| Windows 11 and Server, PowerShell 5 and 7 | install, joining and typing pass automatic tests; nobody looked at it on a real screen yet |
| Warp | Khmer Terminal tab tested on macOS with Khmer Cells Code. Other fonts and platforms unverified |
| iTerm2, Ghostty, WezTerm | not checked |

![Khmer in GNOME Terminal, Konsole, Xfce Terminal, kitty and Alacritty on Linux](docs/linux.png)

Something looks wrong? Type `khmer-font report` and
[tell us](https://github.com/MuyleangIng/khmer-font/issues). A screenshot helps most.

## Known limits

- Khmer copied with the mouse holds private characters. Run `khmer-font copy`, then paste.
  Pasting into the same terminal works without it.
- A full line of Khmer in `vim` can be wider than the window; the line slides when the
  cursor reaches the hidden part.
- macOS `vim` sometimes leaves a wrong letter after redrawing. It does this without
  khmer-font too. Ctrl+L repairs it.
- For SSH from a Mac to Linux, use `KHMER_FONT_WIDTHS=linux khmer-font run ssh host`.

## Build

Run `make help` for the full list. The root [Makefile](Makefile) includes [build](mk/build.mk), [test](mk/test.mk), [Ghostty](mk/ghostty.mk), [demo](mk/demos.mk) and [packaging](mk/artifacts.mk) targets. With GNU Make and a POSIX shell, `make` builds the CLI and `make check` runs formatting checks, vet and Go tests. The direct Go commands below also work without Make.

| Target | Result |
| --- | --- |
| `make all` | CLI, native archive and headers under `bin/`. The archive requires cgo and a C compiler. |
| `make verify` | Go checks, cgo-free engine tests, race detection and C and Zig smoke tests. Use Zig 0.16 for the standalone binding. |
| `make bench` and `make fuzz FUZZTIME=30s` | Engine timings, allocation counts and a bounded layout fuzz run. |
| `make corpus KTE_CORPUS=/path/to/khmer_corpus.json` | Compare the engine with the [pinned reference](benchmarks/results/phase-0.md). |
| `make styles KTE_CORPUS=/path/to/khmer_corpus.json` | Render the macOS [style checks](integrations/ghostty/poc.md#style-and-size-reference-checks) under `bin/fit/styles`. |
| `make pdf` | Export [the slides](presentation.md) to `bin/deck/presentation.pdf` with npx, Marp and Chrome. |
| `make artifacts` | Build the PDF and package the existing offline HTML demos and slide sources in `bin/khmer-rendering.zip`. |
| `make clean` | Remove compiled binaries, headers, PDF and ZIP. Keep captures and experiment evidence. |

For the [macOS Ghostty experiment](integrations/ghostty/poc.md#reproduce), set `HOST` to a disposable worktree and `GHOSTTY_ZIG` to the absolute Zig 0.17.1 executable path. Run `make ghostty-prepare` only on the clean candidate. Run `make ghostty-build` separately in each configuration. Pass the full executable paths as `BASE_APP` and `PATCHED_APP` for `make ghostty-smoke` and `make ghostty-capture`.

The capture target requires `KTE_CORPUS` and a new `CAPTURES` directory. Run the [width probe](integrations/ghostty/poc.md#shaping-and-width-controls) into `REFERENCE` before `make compare`. Override `STYLES`, `CAPTURES` and `REFERENCE` to reuse other result directories. The packaging target uses only `STYLES/styles.html` and `REFERENCE/four-way.html` from those directories.

```bash
go build -o bin/khmer-font ./cmd/khmer-font
```

```bash
go test ./...
```

`go run ./tools/bundle KHMEROS_FOLDER` collects the newest fonts and makes the menu previews.
`internal/khmer/pieces.txt` numbers the pieces: the program and installed fonts must use
the same file.

### Release

Push the commit, then a tag. GitHub publishes the files when that commit has passed all
tests on macOS, Linux and Windows.

```bash
git tag v0.2.0
```

```bash
git push origin v0.2.0
```

## License

The code is under the [MIT license](LICENSE).

Fonts are not part of that license and keep their own. The program holds fonts from Google
Fonts (SIL Open Font License) and Khmer OS fonts by Danh Hong and Open Forum of Cambodia
(LGPL 2.1 or later). `khmer-font licenses` shows every text. Check the license before you
share a converted font.
The letter groups come from the Khmer word list of Unicode ICU
(`internal/khmer/LICENSE-ICU`).

The idea of printing ready-joined Khmer as one-column pieces was first used in
[Rayu](https://github.com/Choeng-Rayu/rayucode-v2/pull/79). This project has its own code.
