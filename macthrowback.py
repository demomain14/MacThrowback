#!/usr/bin/env python3
"""Inspect a Mac and manage Apple-provided full macOS installers."""

import argparse
import curses
import json
import re
import subprocess
import sys


VERSION_PATTERN = re.compile(r"\bVersion:\s*([0-9]+(?:\.[0-9]+)+)")


def require_macos():
    if sys.platform != "darwin":
        raise RuntimeError("MacThrowback must be run on macOS.")


def run_capture(command):
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return result.stdout


def get_mac_info():
    require_macos()
    report = json.loads(
        run_capture(["system_profiler", "SPHardwareDataType", "-json"])
    )
    hardware = report["SPHardwareDataType"][0]
    return {
        "model_name": hardware.get("machine_name") or hardware.get("model_name"),
        "model_identifier": hardware.get("model_identifier"),
        "chip": hardware.get("chip_type") or hardware.get("cpu_type"),
        "cores": hardware.get("total_number_cores"),
        "memory": hardware.get("physical_memory"),
        "macos_version": run_capture(["sw_vers", "-productVersion"]).strip(),
    }


def get_available_installer_versions():
    require_macos()
    output = run_capture(["softwareupdate", "--list-full-installers"])
    return sorted(set(VERSION_PATTERN.findall(output)), key=version_key, reverse=True)


def version_key(version):
    return tuple(int(part) for part in version.split("."))


def print_mac_info(info):
    print("Mac hardware")
    for label, key in (
        ("Model", "model_name"),
        ("Model identifier", "model_identifier"),
        ("Chip / CPU", "chip"),
        ("Cores", "cores"),
        ("Memory", "memory"),
        ("macOS version", "macos_version"),
    ):
        value = info.get(key)
        if value:
            print(f"{label}: {value}")


def command_info(_args):
    print_mac_info(get_mac_info())


def command_compatibility(_args):
    info = get_mac_info()
    versions = get_available_installer_versions()
    print_mac_info(info)
    print("\nFull installers currently offered by Apple for this Mac:")
    if versions:
        for version in versions:
            print(f"  macOS {version}")
    else:
        print("  None reported.")
    print(
        "\nThis is Apple's current installer availability, not a complete "
        "historical compatibility matrix. An older version missing here may "
        "be unsupported or simply no longer offered."
    )
    print(
        "For unsupported-Mac patching, consult OpenCore Legacy Patcher: "
        "https://dortania.github.io/OpenCore-Legacy-Patcher/"
    )


def command_installers(_args):
    versions = get_available_installer_versions()
    if not versions:
        print("Apple currently reports no full installers for this Mac.")
        return
    print("Full macOS installers currently offered by Apple for this Mac:")
    for version in versions:
        print(f"  {version}")


def command_download(args):
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", args.version):
        raise RuntimeError("Version must look like 14.7.2.")
    versions = get_available_installer_versions()
    if args.version not in versions:
        available = ", ".join(versions) if versions else "none"
        raise RuntimeError(
            f"Apple does not currently list macOS {args.version} for this Mac. "
            f"Available versions: {available}"
        )
    subprocess.run(
        [
            "softwareupdate",
            "--fetch-full-installer",
            "--full-installer-version",
            args.version,
        ],
        check=True,
    )


def add_screen_line(screen, y, text, attr=0):
    height, width = screen.getmaxyx()
    if 0 <= y < height and width > 1:
        screen.addnstr(y, 1, text, width - 2, attr)


def draw_screen(screen, title, lines, selected=None):
    screen.erase()
    height, width = screen.getmaxyx()
    if height < 5 or width < 24:
        add_screen_line(screen, 0, "Resize terminal to at least 24x5.")
        screen.refresh()
        return

    screen.border()
    title_attr = curses.A_BOLD
    title_x = max(1, (width - len(title) - 2) // 2)
    screen.addnstr(0, title_x, f" {title} ", max(0, width - title_x - 1), title_attr)
    for index, line in enumerate(lines):
        y = index + 2
        if y >= height - 2:
            break
        attr = curses.A_REVERSE if selected == index else curses.A_NORMAL
        add_screen_line(screen, y, line, attr)
    add_screen_line(screen, height - 2, "↑/↓ Select   Enter Open   q Back/Quit")
    screen.refresh()


def select_item(screen, title, items):
    if not items:
        draw_screen(screen, title, ["No items to display."])
        screen.getch()
        return None

    selected = 0
    while True:
        draw_screen(screen, title, items, selected)
        key = screen.getch()
        if key in (curses.KEY_UP, ord("k")):
            selected = (selected - 1) % len(items)
        elif key in (curses.KEY_DOWN, ord("j")):
            selected = (selected + 1) % len(items)
        elif key in (curses.KEY_ENTER, 10, 13):
            return selected
        elif key in (ord("q"), 27):
            return None


def show_message(screen, title, lines):
    draw_screen(screen, title, lines + ["", "Press any key to continue."])
    screen.getch()


def show_info_screen(screen):
    info = get_mac_info()
    lines = [f"{label}: {info[key]}" for label, key in (
        ("Model", "model_name"),
        ("Model identifier", "model_identifier"),
        ("Chip / CPU", "chip"),
        ("Cores", "cores"),
        ("Memory", "memory"),
        ("macOS version", "macos_version"),
    ) if info.get(key)]
    show_message(screen, "Mac hardware", lines or ["No hardware details found."])


def show_installers_screen(screen):
    versions = get_available_installer_versions()
    lines = [f"macOS {version}" for version in versions] or [
        "Apple reports no full installers for this Mac."
    ]
    show_message(screen, "Apple full installers", lines)


def download_screen(screen):
    versions = get_available_installer_versions()
    if not versions:
        show_message(screen, "Download installer", ["No installers are available."])
        return

    items = [f"macOS {version}" for version in versions] + ["Cancel"]
    selected = select_item(screen, "Choose an installer", items)
    if selected is None or selected == len(versions):
        return

    version = versions[selected]
    draw_screen(screen, "Confirm download", [
        f"Download the macOS {version} full installer?",
        "",
        "Press y to continue, any other key to cancel.",
    ])
    if screen.getch() != ord("y"):
        return

    curses.endwin()
    try:
        command_download(argparse.Namespace(version=version))
    finally:
        curses.reset_prog_mode()
        screen.refresh()
    show_message(screen, "Download complete", [
        f"Apple's installer download for macOS {version} has finished."
    ])


def run_tui(screen):
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    actions = (
        ("Mac hardware", show_info_screen),
        ("Available installers", show_installers_screen),
        ("Download an installer", download_screen),
        ("Quit", None),
    )
    while True:
        selected = select_item(screen, "MacThrowback", [item[0] for item in actions])
        if selected is None or actions[selected][1] is None:
            return
        try:
            actions[selected][1](screen)
        except (
            OSError,
            KeyError,
            IndexError,
            json.JSONDecodeError,
            subprocess.CalledProcessError,
            RuntimeError,
        ) as error:
            detail = getattr(error, "stderr", None)
            message = detail.strip() if detail and detail.strip() else str(error)
            show_message(screen, "Operation failed", [message])


def command_gui(_args):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise RuntimeError("The graphical terminal menu requires an interactive terminal.")
    curses.wrapper(run_tui)


def build_parser():
    parser = argparse.ArgumentParser(
        description="Inspect a Mac and manage Apple-provided full macOS installers.",
        epilog="Run without a command to open the interactive terminal menu.",
    )
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("gui", help="open the interactive terminal menu")
    commands.add_parser("info", help="show this Mac's hardware and macOS details")
    commands.add_parser(
        "compatibility",
        help="show installer versions Apple currently offers for this Mac",
    )
    commands.add_parser(
        "installers", help="list full macOS installers currently offered by Apple"
    )
    download = commands.add_parser(
        "download", help="download an Apple-listed full macOS installer"
    )
    download.add_argument("version", help="installer version, for example 14.7.2")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command is None:
        args.command = "gui"
    handlers = {
        "gui": command_gui,
        "info": command_info,
        "compatibility": command_compatibility,
        "installers": command_installers,
        "download": command_download,
    }
    try:
        handlers[args.command](args)
    except (OSError, KeyError, IndexError, json.JSONDecodeError,
            subprocess.CalledProcessError, RuntimeError) as error:
        detail = getattr(error, "stderr", None)
        message = detail.strip() if detail and detail.strip() else str(error)
        print(f"MacThrowback: {message}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
