# MacThrowback

MacThrowback is a small Python terminal app for inspecting a Mac and downloading
full macOS installers that Apple currently offers for that Mac.

## Requirements

- macOS
- Python 3.9 or newer

## Usage

```sh
python3 macthrowback.py
# Or explicitly:
python3 macthrowback.py gui

# Direct terminal commands remain available:
python3 macthrowback.py info
python3 macthrowback.py compatibility
python3 macthrowback.py installers
python3 macthrowback.py download 14.7.2
```

The default screen is a keyboard-driven terminal interface; use the arrow keys
or `j`/`k` to select items, Enter to open one, and `q` to go back or quit. It
uses Python's standard-library `curses` module and does not create a `.dmg` or
`.pkg`.

`download` invokes Apple's `softwareupdate` utility. It only accepts a version
that Apple currently lists for the Mac; the installer is downloaded using
Apple's own mechanism.

The compatibility report reflects Apple's current installer catalog, not a
complete historical Mac-to-macOS compatibility database. It cannot determine
that every older release is incompatible when Apple no longer offers that
release. MacThrowback does not modify installers, inject drivers, alter system
security settings, or patch an installed operating system. For unsupported-Mac
patching information, see the
[OpenCore Legacy Patcher documentation](https://dortania.github.io/OpenCore-Legacy-Patcher/).

## Tests

```sh
python3 -m unittest discover -s tests
```
