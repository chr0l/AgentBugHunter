"""Command-line surface for harness installation and diagnostics."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .doctor import diagnose, diagnostics_json
from .installer import install, uninstall
from .mcp import burp_server, discover_burp, hackerone_server
from .models import InstallRequest, InstallScope
from .registry import HARNESS_KEYS, resolve_harnesses


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _scope(args: argparse.Namespace) -> InstallScope:
    if getattr(args, "project", False):
        return InstallScope.PROJECT
    return InstallScope(str(getattr(args, "scope", "user")))


def _mcp_servers(args: argparse.Namespace, source_root: Path):
    names = set(getattr(args, "mcp", None) or [])
    servers = []
    if "hackerone" in names:
        servers.append(hackerone_server(source_root))
    if "burp" in names:
        server = None
        if args.burp_url:
            server = burp_server(url=args.burp_url)
        elif args.burp_command:
            server = burp_server(command=args.burp_command, args=tuple(args.burp_arg or ()))
        else:
            server = discover_burp(Path.home())
        if server is None:
            raise ValueError(
                "could not discover a Burp MCP definition; pass --burp-url or "
                "--burp-command with --burp-arg"
            )
        servers.append(server)
    return tuple(servers)


def _print_result(result) -> None:
    print(f"{result.harness}:")
    for path in result.paths:
        print(f"  target  {path}")
    for path in result.changed:
        print(f"  changed {path}")
    if result.skipped:
        print(f"  unchanged {len(result.skipped)} path(s)")
    for warning in result.warnings:
        print(f"  warning {warning}")


def cmd_install(args: argparse.Namespace) -> int:
    source_root = Path(args.source).expanduser().resolve() if args.source else _repo_root()
    project_root = Path(args.project_root or Path.cwd()).expanduser().resolve()
    scope = _scope(args)
    try:
        selected = resolve_harnesses(
            args.harness,
            home=Path.home(),
            project_root=project_root,
        )
        if not selected:
            print(
                "[error] no supported harness detected. Pass --harness "
                f"{','.join(HARNESS_KEYS)} or --harness all.",
                file=sys.stderr,
            )
            return 2
        servers = _mcp_servers(args, source_root)
        request = InstallRequest(
            source_root=source_root,
            harnesses=selected,
            scope=scope,
            home=Path.home(),
            project_root=project_root,
            dry_run=args.dry_run,
            with_commands=not args.no_commands,
            mcp_servers=servers,
            normalize_frontmatter=args.normalize_frontmatter,
        )
        results = install(request)
    except (FileNotFoundError, ValueError) as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 2
    label = "Would install" if args.dry_run else "Installed"
    print(f"{label} CBH for {scope.value} scope: {', '.join(selected)}")
    for result in results:
        _print_result(result)
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    project_root = Path(args.project_root or Path.cwd()).expanduser().resolve()
    try:
        selected = resolve_harnesses(
            args.harness if args.harness else "all",
            home=Path.home(),
            project_root=project_root,
        )
    except ValueError as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 2
    scopes = (
        (InstallScope.USER, InstallScope.PROJECT)
        if args.all_scopes else (_scope(args),)
    )
    results = []
    for scope in scopes:
        results.extend(
            diagnose(
                home=Path.home(),
                project_root=project_root,
                scope=scope,
                harnesses=selected,
            )
        )
    if args.json:
        print(diagnostics_json(results))
    else:
        for item in results:
            print(
                f"{item.display_name:<14} {item.scope.value:<7} "
                f"{item.status:<24} {item.skills:>3} skills  {item.skills_path}"
            )
            for detail in item.details:
                print(f"  {detail}")
    ready = sum(1 for item in results if item.installed)
    return 0 if ready else 1


def cmd_uninstall(args: argparse.Namespace) -> int:
    project_root = Path(args.project_root or Path.cwd()).expanduser().resolve()
    try:
        selected = resolve_harnesses(
            args.harness,
            home=Path.home(),
            project_root=project_root,
        )
    except ValueError as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 2
    results = uninstall(
        home=Path.home(),
        project_root=project_root,
        harnesses=tuple(selected) if selected else None,
        scope=None if args.all_scopes else _scope(args),
        dry_run=args.dry_run,
    )
    print("Would uninstall:" if args.dry_run else "Uninstalled:")
    for result in results:
        _print_result(result)
    return 0


def register(subparsers) -> None:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--harness",
        action="append",
        metavar="NAME",
        help="comma-separated harnesses or repeat: claude,codex,cursor,devin,all,auto",
    )
    common.add_argument(
        "--scope",
        choices=[scope.value for scope in InstallScope],
        default=InstallScope.USER.value,
        help="install/check user-wide or project-local configuration (default: user)",
    )
    common.add_argument(
        "--project",
        action="store_true",
        help="shortcut for --scope project",
    )
    common.add_argument(
        "--project-root",
        help="project directory for --scope project (default: current directory)",
    )

    parser = subparsers.add_parser(
        "install",
        parents=[common],
        help="install CBH into Claude, Codex, Cursor, and Devin",
    )
    parser.add_argument("--source", help="CBH checkout/plugin root (default: inferred)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-commands", action="store_true",
                        help="install skills and rules without portable command wrappers")
    parser.add_argument("--normalize-frontmatter", action="store_true",
                        help="normalize copied skill metadata for strict harness parsers")
    parser.add_argument("--mcp", action="append", choices=["hackerone", "burp"],
                        help="also configure an MCP server; repeat for both")
    parser.add_argument("--burp-url", help="Burp Streamable HTTP MCP endpoint")
    parser.add_argument("--burp-command", help="Burp MCP stdio command")
    parser.add_argument("--burp-arg", action="append", help="argument for --burp-command")
    parser.set_defaults(func=cmd_install)

    doctor = subparsers.add_parser(
        "doctor",
        parents=[common],
        help="inspect harness discovery, installed skills, rules, and MCP config",
    )
    doctor.add_argument("--json", action="store_true")
    doctor.add_argument("--all-scopes", action="store_true")
    doctor.set_defaults(func=cmd_doctor)

    remove = subparsers.add_parser(
        "uninstall",
        parents=[common],
        help="remove manifest-owned CBH files without deleting modified skills",
    )
    remove.add_argument("--dry-run", action="store_true")
    remove.add_argument("--all-scopes", action="store_true")
    remove.set_defaults(func=cmd_uninstall)
