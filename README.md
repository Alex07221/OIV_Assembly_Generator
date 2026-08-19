# OIV Assembly.xml Generator

A Windows desktop GUI tool that generates a fully compliant `assembly.xml`
manifest for **OpenIV** mod packages (`*.oiv`). Strictly follows the
[OpenIV Package Format 2.2 Specification][spec].

Simply fill in the mod metadata, build your nested `<archive>` tree, pick
a source folder — click **Generate** and you get a ready-to-pack
`assembly.xml`. The zip with `assembly.xml + icon.png + content/` can be
directly renamed to `.oiv` and installed with OpenIV.

[spec]: https://github.com/OpenIV-Team/OpenIV-PackageFormat/blob/master/specification/versions/2.2.md

---

## ✨ Features

- **Full OpenIV 2.2 compliance** — outputs namespace-free, CDATA-safe XML
  exactly matching the official spec.
- **Target-game aware** — GTA V / GTA IV / EFLC / Max Payne 3, each with
  its own allowed archive type set (RPF7 / IMG3 RPF2 RPF3 / RPF4).
- **Nested archive tree** — unlimited `<archive>` nesting with editable
  `path` / `type` / `createIfNotExist` per node.
- **Three file actions** — add, replace, delete. Double-click a row to
  edit source/dest paths in-place.
- **Folder scanner** — pick a folder and the tool recursively populates
  the file list for you.
- **Package theming** — pick custom `headerBackground` + `iconBackground`
  ARGB colours, with 6 curated presets, a live preview header and a
  native colour picker.
- **Rich author metadata** — displayName, actionLink, web, Facebook,
  Twitter and YouTube (with the full set of OpenIV `linkKind` values).
- **Modern one-page UI** built with pure Python standard-library
  `tkinter` + `ttk` — **zero third-party dependencies**.
- **6 UI languages** — auto-detects the system locale at startup;
  language switcher in the top-right preserves all entered data:
  🇨🇳 简体中文 · 🇬🇧 English · 🇫🇷 Français · 🇯🇵 日本語 · 🇷🇺 Русский · 🇪🇸 Español
- **Fully portable when packaged** — PyInstaller `--onefile` build just
  needs its sibling `lang/` folder; no install, no runtime, no Python.

---

## 📦 Download

Head over to the [**Releases**][releases] page and grab the latest
`OIV-Assembly-Generator-v*.zip`.

Unzip it anywhere. You will get:

```
OIV-Assembly-Generator.exe
lang/
├── zh.json
├── en.json
├── fr.json
├── ja.json
├── ru.json
└── es.json
```

Double-click `OIV-Assembly-Generator.exe` to launch.
No Python installation required.

[releases]: https://github.com/Alex07221/OIV_Assembly_Generator/releases

---

## 🚀 Usage — Quick Start

1. **Basic Info tab**
   - Fill in the Mod Name, Version (tag is optional) and choose the
     target Game (GTA V / GTA IV / EFLC / Max Payne 3).
   - Fill in at least the **Author Display Name** and the
     **Description** — both are **required** by the OpenIV spec.

2. **Package Colors tab**
   - Customize `headerBackground` (with the `useBlackTextColor` toggle)
     and `iconBackground`.
   - Use one of the 6 one-click presets, or open the system colour
     picker. The preview title updates in real time.

3. **Content tab**
   - Click **Add Archive** to create `<archive>` nodes; right-click a
     node to add child archives, edit node properties or delete.
   - Click **Browse Folder** to add every file inside a folder as an
     `<add>` entry. Use **Add File** / **Add Delete** for single-file
     operations.
   - In the right-hand panel set each node's archive `path`, `type`
     (auto-restricted by target game), and `createIfNotExist`.
   - Select any file row to edit its action type, source (relative to
     your local `content/` folder) and destination path inside the
     archive.
   - Double-click a row for quick inline edit of source + dest.

4. **Generate**
   - Click the big **Generate** button at the bottom. Choose an output
     folder. The tool writes `assembly.xml` and, if a source folder was
     provided, copies the source tree next to it so you can zip
     everything into an `.oiv` straight away.
   - If anything is wrong (missing description, bad archive type,
     duplicate UUID…) you get an error dialog with the exact field to
     fix.

5. **Pack the .oiv**
   Take the generated folder, zip the contents (NOT the folder itself)
   so that `assembly.xml` sits at the root of the zip. Rename the
   resulting file from `*.zip` to `*.oiv`. Done.

---

## 🔧 Build from source

### Requirements

- Windows (the tool runs fine on other platforms but OpenIV itself is
  Windows-only).
- **Python 3.9+** (tkinter included — make sure you enabled *TCL/TK* in
  the Python installer).

### Run from source

```bat
git clone git@github.com:Alex07221/OIV_Assembly_Generator.git
cd OIV_Assembly_Generator
python oiv_gen_v8.py
```

### Build a standalone .exe

One command (uses PyInstaller):

```bat
build.bat
```

Or call PyInstaller manually:

```bat
pip install pyinstaller
pyinstaller --onefile --noconsole --name OIV-Assembly-Generator ^
    --add-data "lang;lang" oiv_gen_v8.py
```

After the build you will find:

| File                            | Purpose                                        |
|---------------------------------|------------------------------------------------|
| `dist\OIV-Assembly-Generator.exe` | Single-file executable (runs on any Windows PC with no Python) |
| `dist\lang\*.json`              | UI translation files — **must be kept next to the exe** |
| `dist\OIV-Assembly-Generator-v1.0.0.zip` | Ready-to-upload release zip |

---

## 🧾 OpenIV Package Format 2.2

This tool implements the **2.2** version of the official spec:

> https://github.com/OpenIV-Team/OpenIV-PackageFormat/blob/master/specification/versions/2.2.md

Implemented surfaces:
- `<package>` with `version="2.2"`, auto-generated UUID `id`, `target`.
- `<metadata>`: `<name>`, `<version major minor [tag]>`, `<author>` with
  all five link kinds, `<description>` / `<largeDescription>` /
  `<licence>` all wrapped in `<!CDATA[ ]]>`.
- `<colors>`: `<headerBackground useBlackTextColor>` + `<iconBackground>`
  in ARGB `$FFFFFFFF` hex format.
- `<content>` with nested `<archive path type createIfNotExist>` nodes
  and per-file `<add source>`, `<replace source>` and `<delete>`
  commands.

Not yet implemented (planned for future releases):
- `<add>` / `<delete>` file commands directly under `<content>` (for
  ASI loaders, `.ini`, `.dll` and other loose game-folder files).
- `<defragmentation>`, `<text>`, `<xml>` and GTA V PSO/META commands.

If you need any of these please open an Issue or a PR.

---

## 📝 License

MIT — do what you want, credit appreciated but not required.
