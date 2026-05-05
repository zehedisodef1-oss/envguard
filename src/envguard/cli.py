"""CLI entry point for envguard."""

from __future__ import annotations

import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .core import check_env, compare_envs, template_env
from .crypto import decrypt_file, encrypt_file
from .generator import GENERATORS
from .validator import validate_env

console = Console()


def _resolve(path: str) -> Path:
    return Path(path).resolve()


@click.group()
@click.version_option(package_name="envguard")
def main():
    """🔒 envguard — Audit, encrypt and manage your .env files."""
    pass


@main.command()
@click.argument("env_file", default=".env")
@click.option("--require", "-r", multiple=True, help="Required key (can be used multiple times)")
def check(env_file: str, require: tuple):
    """Check .env file for issues."""
    path = _resolve(env_file)
    if not path.exists():
        console.print(f"[red]✗ File not found:[/red] {path}")
        sys.exit(1)

    console.print(Panel(f"🔍 Checking [cyan]{path.name}[/cyan]", style="bold blue"))

    result = check_env(path, required_keys=list(require) if require else None)

    # Duplicates
    if result.duplicates:
        console.print("\n[bold red]⚠ Duplicate Keys:[/bold red]")
        for key, lines in result.duplicates.items():
            console.print(f"  [yellow]{key}[/yellow] found on lines {lines}")

    # Weak secrets
    if result.weak_secrets:
        console.print("\n[bold red]⚠ Weak Secrets:[/bold red]")
        for ws in result.weak_secrets:
            console.print(f"  Line {ws['line']}: [yellow]{ws['key']}[/yellow] — {ws['reason']}")

    # Missing required
    if result.missing_required:
        console.print("\n[bold red]✗ Missing Required Keys:[/bold red]")
        for key in result.missing_required:
            console.print(f"  [red]• {key}[/red]")

    # Summary
    total_vars = len([e for e in result.entries if e.key and not e.is_comment and not e.is_empty])
    issues = len(result.duplicates) + len(result.weak_secrets) + len(result.missing_required)

    if issues == 0:
        console.print(f"\n[bold green]✓ All good![/bold green] {total_vars} variables checked, no issues found.")
    else:
        console.print(f"\n[bold yellow]Found {issues} issue(s) in {total_vars} variables.[/bold yellow]")


@main.command()
@click.argument("file_a")
@click.argument("file_b")
def compare(file_a: str, file_b: str):
    """Compare two .env files."""
    pa, pb = _resolve(file_a), _resolve(file_b)
    for p in (pa, pb):
        if not p.exists():
            console.print(f"[red]✗ File not found:[/red] {p}")
            sys.exit(1)

    console.print(Panel(f"📊 Comparing [cyan]{pa.name}[/cyan] ↔ [cyan]{pb.name}[/cyan]", style="bold blue"))
    result = compare_envs(pa, pb)

    if result["only_in_a"]:
        console.print(f"\n[bold yellow]Only in {pa.name}:[/bold yellow]")
        for k, v in result["only_in_a"].items():
            console.print(f"  [green]+ {k}=[dim]{v[:30]}{'…' if len(v) > 30 else ''}[/dim][/green]")

    if result["only_in_b"]:
        console.print(f"\n[bold yellow]Only in {pb.name}:[/bold yellow]")
        for k, v in result["only_in_b"].items():
            console.print(f"  [blue]+ {k}=[dim]{v[:30]}{'…' if len(v) > 30 else ''}[/dim][/blue]")

    if result["different"]:
        console.print("\n[bold red]Different values:[/bold red]")
        table = Table(show_header=True)
        table.add_column("Key", style="bold")
        table.add_column(pa.name, style="red")
        table.add_column(pb.name, style="green")
        for k, (va, vb) in result["different"].items():
            table.add_row(k, va[:40], vb[:40])
        console.print(table)

    same_count = len(result["same"])
    diff_count = len(result["different"]) + len(result["only_in_a"]) + len(result["only_in_b"])
    console.print(f"\n[dim]{same_count} identical, {diff_count} different[/dim]")


@main.command()
@click.option("--type", "-t", "secret_type", type=click.Choice(list(GENERATORS.keys())), default="secret", help="Type of secret to generate")
@click.option("--count", "-n", default=1, help="Number of secrets to generate")
def generate(secret_type: str, count: int):
    """Generate strong secrets."""
    label, gen_func = GENERATORS[secret_type]
    console.print(Panel(f"🔑 Generating {count}x [cyan]{label}[/cyan]", style="bold blue"))
    for _ in range(count):
        value = gen_func()
        console.print(f"  [green]{value}[/green]")


@main.command()
@click.argument("env_file")
@click.option("--output", "-o", default=None, help="Output file path")
def encrypt(env_file: str, output: str | None):
    """Encrypt an env file with AES-256."""
    path = _resolve(env_file)
    if not path.exists():
        console.print(f"[red]✗ File not found:[/red] {path}")
        sys.exit(1)

    out = _resolve(output) if output else None
    result_path = encrypt_file(path, out)
    console.print(f"[bold green]✓ Encrypted:[/bold green] {result_path}")


@main.command()
@click.argument("enc_file")
@click.option("--output", "-o", default=None, help="Output file path")
def decrypt(enc_file: str, output: str | None):
    """Decrypt an encrypted env file."""
    path = _resolve(enc_file)
    if not path.exists():
        console.print(f"[red]✗ File not found:[/red] {path}")
        sys.exit(1)

    out = _resolve(output) if output else None
    result_path = decrypt_file(path, out)
    console.print(f"[bold green]✓ Decrypted:[/bold green] {result_path}")


@main.command()
@click.argument("env_file", default=".env")
def template(env_file: str):
    """Generate a template from an env file (hides values)."""
    path = _resolve(env_file)
    if not path.exists():
        console.print(f"[red]✗ File not found:[/red] {path}")
        sys.exit(1)

    output = template_env(path)
    click.echo(output, nl=False)


@main.command()
@click.argument("env_file")
@click.argument("schema_file")
def validate(env_file: str, schema_file: str):
    """Validate an env file against a JSON schema."""
    env_path = _resolve(env_file)
    schema_path = _resolve(schema_file)

    for p, name in ((env_path, "env"), (schema_path, "schema")):
        if not p.exists():
            console.print(f"[red]✗ {name.title()} file not found:[/red] {p}")
            sys.exit(1)

    console.print(Panel(f"✅ Validating [cyan]{env_path.name}[/cyan] against [cyan]{schema_path.name}[/cyan]", style="bold blue"))
    errors = validate_env(env_path, schema_path)

    if errors:
        console.print(f"\n[bold red]✗ Validation failed ({len(errors)} error(s)):[/bold red]")
        for err in errors:
            console.print(f"  [red]• {err['key']}:[/red] {err['error']}")
        sys.exit(1)
    else:
        console.print("[bold green]✓ All validations passed![/bold green]")


if __name__ == "__main__":
    main()
