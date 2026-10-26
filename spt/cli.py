"""CLI entry point and user interface for SPT (Spotify Downloader)."""

import argparse
import os
import subprocess
import sys
import time

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.prompt import Prompt
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

from spt import __version__
from spt.config import get_deezer_arl, save_config
from spt.downloader import (
    DEFAULT_DOWNLOAD_DIR,
    download_spotify,
    find_cookie_file,
    find_ffmpeg_binary,
    find_spotdl_binary,
    get_default_output_dir,
)
from spt.validator import validate_spotify_url, SpotifyLinkInfo

console = Console() if HAS_RICH else None


def print_banner() -> None:
    """Print the SPT ASCII art banner and application info."""
    banner_text = (
        "  ____  ____ _____ \n"
        " / ___||  _ \\_   _|\n"
        " \\___ \\| |_) || |  \n"
        "  ___) |  __/ | |  \n"
        " |____/|_|    |_|  Spotify CLI Downloader\n"
    )
    if HAS_RICH and console:
        panel = Panel(
            Text(banner_text, style="bold green") +
            Text(f"Version {__version__}  •  Downloads directly to ~/Downloads/SPT downloader\n", style="dim"),
            subtitle="[cyan]Ultra-Fast Downloads • Deezer CDN & YouTube Music Multi-Engine[/cyan]",
            border_style="green",
        )
        console.print(panel)
    else:
        print("\n" + banner_text)
        print(f"Version {__version__} • Downloads to ~/Downloads/SPT downloader\n")


def print_info(message: str) -> None:
    """Print an informational message."""
    if HAS_RICH and console:
        console.print(f"[bold cyan]ℹ[/bold cyan] {message}")
    else:
        print(f"[*] {message}")


def print_success(message: str) -> None:
    """Print a success message."""
    if HAS_RICH and console:
        console.print(f"[bold green]✔[/bold green] {message}")
    else:
        print(f"[+] {message}")


def print_error(message: str) -> None:
    """Print an error message."""
    if HAS_RICH and console:
        console.print(f"[bold red]✘ Error:[/bold red] {message}")
    else:
        print(f"[-] Error: {message}", file=sys.stderr)


def open_folder_in_finder(folder_path: str) -> None:
    """Open the target folder in macOS Finder or default file explorer."""
    try:
        if sys.platform == "darwin":
            subprocess.run(["open", folder_path], check=False)
        elif sys.platform.startswith("linux"):
            subprocess.run(["xdg-open", folder_path], check=False)
        elif sys.platform == "win32":
            os.startfile(folder_path)  # type: ignore[attr-defined]
    except Exception:
        pass


def check_prerequisites(engine: str = "auto") -> bool:
    """Check if spotdl and ffmpeg are accessible."""
    spotdl_path = find_spotdl_binary()
    ffmpeg_path = find_ffmpeg_binary()

    has_error = False

    if engine != "deezer" and not spotdl_path:
        print_error(
            "spotdl is not installed or not found in PATH.\n"
            "Please run: pip install -r requirements.txt (or ./setup.sh)"
        )
        has_error = True

    if not ffmpeg_path:
        print_error(
            "ffmpeg is not found on your system.\n"
            "On macOS, you can install it via Homebrew: brew install ffmpeg"
        )
        has_error = True

    return not has_error


def build_parser() -> argparse.ArgumentParser:
    """Build the command line argument parser."""
    parser = argparse.ArgumentParser(
        prog="spt",
        description="SPT - Fast Spotify downloader for songs, albums, and playlists.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  spt https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT\n"
            "  spt https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M\n"
            "  spt --engine deezer --arl <YOUR_ARL> https://open.spotify.com/track/...\n"
            "  spt --set-arl <YOUR_ARL>      # Save Deezer ARL token permanently\n"
            "  spt                           # launches interactive prompt\n"
        ),
    )

    parser.add_argument(
        "link",
        nargs="?",
        default=None,
        help="Spotify link (song, album, playlist, or artist URL). If omitted, prompts interactively.",
    )

    parser.add_argument(
        "-o",
        "--output",
        default=get_default_output_dir(),
        help=f"Custom destination folder (default: {DEFAULT_DOWNLOAD_DIR}).",
    )

    parser.add_argument(
        "-f",
        "--format",
        default="mp3",
        choices=["mp3", "m4a", "flac", "opus", "ogg", "wav"],
        help="Audio format to download/convert to (default: mp3).",
    )

    parser.add_argument(
        "-b",
        "--bitrate",
        default="320k",
        choices=["320k", "256k", "192k", "128k", "auto"],
        help="Audio bitrate quality (default: 320k).",
    )

    parser.add_argument(
        "--engine",
        default="auto",
        choices=["auto", "spotdl", "deezer"],
        help="Download engine to use. 'deezer' downloads directly from Deezer CDN (fastest, requires ARL). (default: auto)",
    )

    parser.add_argument(
        "--arl",
        default=None,
        help="Deezer ARL token for ultra-fast direct CDN downloads.",
    )

    parser.add_argument(
        "--set-arl",
        default=None,
        metavar="ARL_TOKEN",
        help="Save your Deezer ARL cookie permanently to configuration.",
    )

    parser.add_argument(
        "--threads",
        type=int,
        default=8,
        help="Number of parallel download threads for albums and playlists (default: 8).",
    )

    parser.add_argument(
        "--no-fast",
        action="store_true",
        help="Disable speed optimization (enables querying all external lyrics providers).",
    )

    parser.add_argument(
        "--flat",
        action="store_true",
        help="Download tracks directly into output folder without creating album/playlist subdirectories.",
    )

    parser.add_argument(
        "--cookie-file",
        default=None,
        help="Path to YouTube cookies.txt file for bypassing bot detection.",
    )

    parser.add_argument(
        "--cookies-from-browser",
        default=None,
        choices=["chrome", "firefox", "safari", "brave", "edge", "opera", "chromium"],
        help="Load cookies directly from browser (e.g., chrome, safari).",
    )

    parser.add_argument(
        "--open",
        action="store_true",
        help="Automatically open the download folder in Finder when finished.",
    )

    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"SPT {__version__}",
    )

    return parser


def prompt_for_link() -> str | None:
    """Interactively prompt user for a Spotify link."""
    while True:
        try:
            if HAS_RICH:
                user_input = Prompt.ask("\n[bold cyan]Paste Spotify link[/bold cyan] (or 'q' to quit)")
            else:
                user_input = input("\nPaste Spotify link (or 'q' to quit): ")

            cleaned = user_input.strip()
            if not cleaned or cleaned.lower() in {"q", "quit", "exit"}:
                return None

            info = validate_spotify_url(cleaned)
            if info.is_valid:
                return cleaned
            else:
                print_error(info.error_message or "Invalid Spotify link. Please try again.")
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            return None


def run_download_job(
    link: str,
    output_dir: str,
    audio_format: str,
    bitrate: str,
    flat: bool,
    open_folder: bool,
    engine: str = "auto",
    arl: str | None = None,
    threads: int = 8,
    fast: bool = True,
    cookie_file: str | None = None,
    cookies_from_browser: str | None = None,
) -> int:
    """Validate, report, and execute a Spotify download."""
    info = validate_spotify_url(link)
    if not info.is_valid:
        print_error(info.error_message or "Invalid link")
        return 1

    item_type = (info.link_type or "item").capitalize()
    print_info(f"Detected [bold green]{item_type}[/bold green]: {info.clean_url}")
    print_info(f"Target folder: [bold yellow]{output_dir}[/bold yellow]")
    print_info(f"Audio format: [cyan]{audio_format.upper()}[/cyan] ({bitrate})")

    resolved_arl = get_deezer_arl(arl)
    if info.link_type == "track" and audio_format in {"mp3", "flac"} and (
        engine == "deezer" or (engine == "auto" and resolved_arl)
    ):
        print_info("Active Engine: [bold magenta]Deezer (Direct CDN)[/bold magenta] ⚡")
    else:
        print_info(f"Active Engine: [bold cyan]spotDL (Parallel: {threads} threads, Fast: {fast})[/bold cyan]")
        resolved_cookie = find_cookie_file(cookie_file)
        if resolved_cookie:
            print_info(f"Using cookies: [dim]{resolved_cookie}[/dim]")
        elif cookies_from_browser:
            print_info(f"Using cookies from browser: [cyan]{cookies_from_browser}[/cyan]")

    start_time = time.time()
    try:
        ret = download_spotify(
            url_or_info=info,
            output_dir=output_dir,
            audio_format=audio_format,
            bitrate=bitrate,
            flat=flat,
            engine=engine,
            arl=arl,
            threads=threads,
            fast=fast,
            cookie_file=cookie_file,
            cookies_from_browser=cookies_from_browser,
        )
    except Exception as exc:
        print_error(f"Download failed: {exc}")
        return 1

    elapsed = time.time() - start_time
    if ret == 0:
        print_success(f"Finished downloading in {elapsed:.1f}s!")
        print_success(f"Files saved in: {output_dir}")
        if open_folder:
            open_folder_in_finder(output_dir)
        return 0
    else:
        print_error(f"Download process exited with code {ret}.")
        return ret


def main(argv: list[str] | None = None) -> int:
    """Main entry point for CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    # Handle saving ARL
    if args.set_arl:
        save_config({"deezer_arl": args.set_arl.strip()})
        print_success("Saved Deezer ARL to ~/.config/spt/config.json")
        if not args.link:
            return 0

    print_banner()

    if not check_prerequisites(engine=args.engine):
        return 1

    link = args.link
    interactive = False

    if not link:
        interactive = True
        link = prompt_for_link()
        if not link:
            return 0

    fast_mode = not args.no_fast

    exit_code = run_download_job(
        link=link,
        output_dir=args.output,
        audio_format=args.format,
        bitrate=args.bitrate,
        flat=args.flat,
        open_folder=args.open,
        engine=args.engine,
        arl=args.arl,
        threads=args.threads,
        fast=fast_mode,
        cookie_file=args.cookie_file,
        cookies_from_browser=args.cookies_from_browser,
    )

    if interactive and exit_code == 0:
        while True:
            next_link = prompt_for_link()
            if not next_link:
                break
            run_download_job(
                link=next_link,
                output_dir=args.output,
                audio_format=args.format,
                bitrate=args.bitrate,
                flat=args.flat,
                open_folder=args.open,
                engine=args.engine,
                arl=args.arl,
                threads=args.threads,
                fast=fast_mode,
                cookie_file=args.cookie_file,
                cookies_from_browser=args.cookies_from_browser,
            )

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
