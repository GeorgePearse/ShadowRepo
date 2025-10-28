"""CLI interface for shadow repo."""

from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from shadow_repo.sync import SyncManager
from shadow_repo.config import Config

console = Console()


@click.group()
@click.pass_context
def main(ctx: click.Context) -> None:
    """Shadow repo - sync files between a working directory and two separate git repositories."""
    ctx.ensure_object(dict)
    ctx.obj["work_dir"] = Path.cwd()


@main.command()
@click.argument("remote_url")
@click.pass_context
def init(ctx: click.Context, remote_url: str) -> None:
    """Initialize shadow repository.

    Args:
        remote_url: Remote URL for shadow repository
    """
    work_dir = ctx.obj["work_dir"]

    try:
        manager = SyncManager(work_dir)
        console.print("[yellow]Initializing shadow repository...[/yellow]")
        manager.initialize(remote_url)
        console.print("[green]✓ Shadow repository initialized[/green]")
        console.print(f"  Remote: {remote_url}")
        console.print(f"  Config: {work_dir / '.shadow.yaml'}")
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        raise click.Abort()


@main.command()
@click.argument("pattern")
@click.pass_context
def add(ctx: click.Context, pattern: str) -> None:
    """Add a pattern for shadow-tracked files.

    Args:
        pattern: Gitignore-style pattern
    """
    work_dir = ctx.obj["work_dir"]

    try:
        manager = SyncManager(work_dir)
        console.print(f"[yellow]Adding pattern: {pattern}[/yellow]")
        manager.add_pattern(pattern)
        console.print(f"[green]✓ Pattern added[/green]")
        console.print("[cyan]Updated .gitignore files[/cyan]")
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        raise click.Abort()


@main.command()
@click.pass_context
def status(ctx: click.Context) -> None:
    """Show sync status."""
    work_dir = ctx.obj["work_dir"]

    try:
        manager = SyncManager(work_dir)
        status_info = manager.status()

        if not status_info.get("initialized"):
            console.print("[red]Shadow repository not initialized[/red]")
            return

        if "error" in status_info:
            console.print(f"[red]Error: {status_info['error']}[/red]")
            return

        # Main table
        table = Table(title="Repository Status")
        table.add_column("Repository", style="cyan")
        table.add_column("Status", style="green")

        table.add_row("Main", status_info["main_repo"]["status"] or "clean")
        table.add_row("Shadow", status_info["shadow_repo"]["status"] or "clean")

        console.print(table)

        # Patterns
        if status_info.get("patterns"):
            console.print("\n[cyan]Shadow-tracked patterns:[/cyan]")
            for pattern in status_info["patterns"]:
                console.print(f"  • {pattern}")
        else:
            console.print("\n[yellow]No shadow-tracked patterns defined[/yellow]")
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        raise click.Abort()


@main.command()
@click.option("--pull-main", is_flag=True, default=True, help="Pull main repo")
@click.option("--pull-shadow", is_flag=True, default=True, help="Pull shadow repo")
@click.pass_context
def sync(ctx: click.Context, pull_main: bool, pull_shadow: bool) -> None:
    """Sync both repositories with remotes."""
    work_dir = ctx.obj["work_dir"]

    try:
        manager = SyncManager(work_dir)
        console.print("[yellow]Syncing repositories...[/yellow]")

        results = manager.sync(pull_main=pull_main, pull_shadow=pull_shadow)

        table = Table(title="Sync Results")
        table.add_column("Repository", style="cyan")
        table.add_column("Result", style="green")

        for repo, result in results.items():
            style = "green" if "error" not in result else "red"
            table.add_row(repo, result, style=style)

        console.print(table)
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        raise click.Abort()


@main.command()
@click.argument("message")
@click.option("--files", "-f", multiple=True, help="Specific files to commit")
@click.option("--repo", type=click.Choice(["main", "shadow", "both"]), default="both")
@click.pass_context
def commit(ctx: click.Context, message: str, files: tuple, repo: str) -> None:
    """Commit changes to repository/repositories.

    Args:
        message: Commit message
        files: Specific files to commit
        repo: Which repo to commit to
    """
    work_dir = ctx.obj["work_dir"]

    try:
        manager = SyncManager(work_dir)
        file_list = list(files) if files else None

        results = {}

        if repo in ("main", "both"):
            console.print("[yellow]Committing to main repo...[/yellow]")
            hash_val = manager.commit_main(message, file_list)
            results["main"] = hash_val

        if repo in ("shadow", "both"):
            console.print("[yellow]Committing to shadow repo...[/yellow]")
            hash_val = manager.commit_shadow(message, file_list)
            results["shadow"] = hash_val

        table = Table(title="Commit Results")
        table.add_column("Repository", style="cyan")
        table.add_column("Result", style="green")

        for repo_name, result in results.items():
            table.add_row(repo_name, result[:8] if len(result) > 8 else result)

        console.print(table)
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        raise click.Abort()


@main.command()
@click.option("--repo", type=click.Choice(["main", "shadow", "both"]), default="both")
@click.pass_context
def push(ctx: click.Context, repo: str) -> None:
    """Push changes to remote repositories.

    Args:
        repo: Which repo to push
    """
    work_dir = ctx.obj["work_dir"]

    try:
        manager = SyncManager(work_dir)
        console.print("[yellow]Pushing to remotes...[/yellow]")

        results = manager.push_all()

        table = Table(title="Push Results")
        table.add_column("Repository", style="cyan")
        table.add_column("Result", style="green")

        for repo_name, result in results.items():
            style = "green" if "error" not in result else "red"
            table.add_row(repo_name, result, style=style)

        console.print(table)
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        raise click.Abort()


@main.command()
@click.argument("file_path")
@click.pass_context
def info(ctx: click.Context, file_path: str) -> None:
    """Show which repo tracks a file.

    Args:
        file_path: File path
    """
    work_dir = ctx.obj["work_dir"]

    try:
        manager = SyncManager(work_dir)
        info_dict = manager.get_info(file_path)

        console.print(Panel(f"File: [cyan]{info_dict['file']}[/cyan]"))
        console.print(f"Repository: [bold]{info_dict['repo']}[/bold]")

        if info_dict.get("patterns"):
            console.print("\nMatching patterns:")
            for pattern in info_dict["patterns"]:
                console.print(f"  • {pattern}")
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        raise click.Abort()


@main.command()
@click.option("--repo", type=click.Choice(["main", "shadow"]), default="main")
@click.option("-n", "--max-count", default=10, help="Number of commits to show")
@click.pass_context
def log(ctx: click.Context, repo: str, max_count: int) -> None:
    """Show commit log.

    Args:
        repo: Repository name
        max_count: Number of commits to show
    """
    work_dir = ctx.obj["work_dir"]

    try:
        manager = SyncManager(work_dir)
        log_output = manager.log(repo, max_count)
        console.print(f"[cyan]{repo.upper()} REPO:[/cyan]")
        console.print(log_output)
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        raise click.Abort()


if __name__ == "__main__":
    main()
