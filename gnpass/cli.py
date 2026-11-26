"""Command line entry point for gnpass."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gnpass import __version__
from gnpass.generator import LEVELS, generate
from gnpass.profile import ProfileLoadError, load_profile

BANNER = (
    "gnpass: defensive password-strength assessment only. Use only with "
    "explicit authorization. Unauthorized access attempts may violate "
    "law or policy and may result in disciplinary, civil, or criminal "
    "consequences. You are responsible for your use."
)


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser.

    Returns:
        A fully configured parser for the ``gnpass`` command.
    """
    parser = argparse.ArgumentParser(
        prog="gnpass",
        description=(
            "Generate a candidate password wordlist from a test "
            "subject's known personal details, for use in an "
            "authorized password-strength audit."
        ),
    )
    # The profile is required because the generator is intentionally
    # personal-detail driven rather than a generic dictionary utility.
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    parser.add_argument(
        "-i", "--profile", required=True,
        help="Path to a JSON test-subject profile.",
    )

    parser.add_argument(
        "--level", choices=LEVELS, default="medium",
        help=(
            "How aggressively to expand candidates. basic: names and dates "
            "with simple suffixes. medium (default): adds leetspeak and "
            "name+date combinations. full: adds two-word combinations and "
            "a longer suffix list. Each level is larger and slower than the last."
        ),
    )
    parser.add_argument(
        "--min-length", type=int, default=4,
        help="Drop candidates shorter than this many characters (default: 4).",
    )
    parser.add_argument(
        "--max", dest="max_candidates", default="50000",
        help="Cap the number of candidates kept, shortest first. Use 'none' to disable (default: 50000).",
    )

    parser.add_argument(
        "-o", "--output", default="-",
        help="Output file path, one candidate per line. Default: - (stdout).",
    )
    parser.add_argument(
        "--quiet", action="store_true",
        help="Suppress the summary line and banner on stderr.",
    )
    return parser


def _parse_max(value: str) -> int | None:
    """Parse the candidate limit supplied by the user.

    Args:
        value: A positive integer or the keyword ``none``/``unlimited``.

    Returns:
        The requested integer limit, or ``None`` when output is uncapped.

    Raises:
        SystemExit: If the value is not an integer or positive limit.
    """
    if value.strip().lower() in ("none", "unlimited"):
        return None
    try:
        n = int(value)
    except ValueError:
        raise SystemExit(f"gnpass: --max must be an integer or 'none', got {value!r}")
    if n <= 0:
        raise SystemExit("gnpass: --max must be a positive integer, or 'none'")
    return n


def main(argv: list[str] | None = None) -> int:
    """Run the command-line candidate generation workflow.

    Args:
        argv: Optional argument vector, excluding the executable name.

    Returns:
        ``0`` on success, or ``2`` for a usage, input, or output error.
    """
    args = build_parser().parse_args(argv)

    if not args.quiet:
        print(BANNER, file=sys.stderr)

    try:
        profile = load_profile(Path(args.profile))
    except ProfileLoadError as exc:
        print(f"gnpass: {exc}", file=sys.stderr)
        return 2

    if not profile.base_words() and profile.birthday is None:
        print("gnpass: no usable input (name produced no words, and no birthday given)", file=sys.stderr)
        return 2

    max_candidates = _parse_max(args.max_candidates)
    if args.min_length < 0:
        print("gnpass: --min-length must be zero or a positive integer", file=sys.stderr)
        return 2
    try:
        candidates = generate(
            profile,
            level=args.level,
            max_candidates=max_candidates,
            min_length=args.min_length,
        )
    except ValueError as exc:
        print(f"gnpass: {exc}", file=sys.stderr)
        return 2

    text = "\n".join(candidates) + ("\n" if candidates else "")
    if args.output == "-":
        # Writing text in one operation avoids interleaving candidate lines
        # with the diagnostic summary written to stderr.
        sys.stdout.write(text)
    else:
        try:
            with open(args.output, "w", encoding="utf-8") as fh:
                fh.write(text)
        except OSError as exc:
            print(f"gnpass: could not write output {args.output!r}: {exc}", file=sys.stderr)
            return 2

    if not args.quiet:
        destination = "stdout" if args.output == "-" else args.output
        print(
            f"gnpass: wrote {len(candidates)} candidates to {destination} "
            f"(level={args.level}, min_length={args.min_length})",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
