"""CLI interface for the PE/Real Estate sponsor contact scraper."""

import logging
import sys

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from pe_scraper.orchestrator import ScraperOrchestrator

console = Console()


def setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    # Quiet down noisy libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)


@click.group()
@click.option("--db", default="pe_contacts.db", help="SQLite database path")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging")
@click.pass_context
def cli(ctx, db, verbose):
    """PE & Real Estate Sponsor Contact Scraper.

    Scrape public data sources (SEC EDGAR, FINRA BrokerCheck, company websites)
    for verified contact information on small and mid-level private equity
    and real estate fund sponsors.
    """
    setup_logging(verbose)
    ctx.ensure_object(dict)
    ctx.obj["db"] = db


@cli.command()
@click.argument("query")
@click.option("--sources", "-s", multiple=True,
              type=click.Choice(["sec_edgar", "sec_form_d", "finra", "all"]),
              default=["all"], help="Data sources to search")
@click.option("--max-results", "-n", default=50, help="Max results per source")
@click.option("--no-enrich", is_flag=True, help="Skip website enrichment")
@click.option("--export", "-e", type=click.Choice(["csv", "json", "excel", "all"]),
              help="Export format")
@click.pass_context
def search(ctx, query, sources, max_results, no_enrich, export):
    """Search for PE/RE sponsors by keyword.

    Examples:
        pe-scraper search "private equity real estate"
        pe-scraper search "multifamily fund" -s sec_form_d -e csv
        pe-scraper search "growth equity" --no-enrich
    """
    db = ctx.obj["db"]

    source_list = None
    if "all" not in sources:
        source_list = list(sources)

    console.print(Panel(
        f"[bold]Searching for:[/bold] {query}\n"
        f"[bold]Sources:[/bold] {', '.join(source_list or ['all'])}\n"
        f"[bold]Max results:[/bold] {max_results}",
        title="PE/RE Contact Scraper",
    ))

    with ScraperOrchestrator(db_path=db) as orch:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Searching public databases...", total=None)
            firms = orch.search_all(
                query,
                sources=source_list,
                enrich_websites=not no_enrich,
                max_results=max_results,
            )
            progress.update(task, description=f"Found {len(firms)} firms")

        _display_results(firms)

        if export:
            _do_export(orch, export)

        stats = orch.get_stats()
        console.print(f"\n[bold]Database totals:[/bold] {stats['total_firms']} firms, "
                       f"{stats['total_contacts']} contacts, "
                       f"{stats['verified_firms']} verified")


@cli.command()
@click.option("--max-aum", default=5e9, help="Maximum AUM filter (dollars)")
@click.option("--no-enrich", is_flag=True, help="Skip website enrichment")
@click.option("--export", "-e", type=click.Choice(["csv", "json", "excel", "all"]),
              help="Export format")
@click.pass_context
def pe_sponsors(ctx, max_aum, no_enrich, export):
    """Search for small/mid private equity sponsors.

    Searches SEC EDGAR, Form D filings, and FINRA for PE fund managers
    with AUM under the specified threshold (default $5B).
    """
    db = ctx.obj["db"]

    console.print(Panel(
        f"[bold]Target:[/bold] Private Equity Sponsors\n"
        f"[bold]Max AUM:[/bold] ${max_aum:,.0f}",
        title="PE Sponsor Search",
    ))

    with ScraperOrchestrator(db_path=db) as orch:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Searching for PE sponsors...", total=None)
            firms = orch.search_pe_sponsors(max_aum=max_aum, enrich=not no_enrich)
            progress.update(task, description=f"Found {len(firms)} PE sponsors")

        _display_results(firms)

        if export:
            _do_export(orch, export)


@cli.command()
@click.option("--max-aum", default=5e9, help="Maximum AUM filter (dollars)")
@click.option("--no-enrich", is_flag=True, help="Skip website enrichment")
@click.option("--export", "-e", type=click.Choice(["csv", "json", "excel", "all"]),
              help="Export format")
@click.pass_context
def re_sponsors(ctx, max_aum, no_enrich, export):
    """Search for small/mid real estate sponsors.

    Searches SEC EDGAR, Form D filings, and FINRA for real estate fund
    managers with AUM under the specified threshold (default $5B).
    """
    db = ctx.obj["db"]

    console.print(Panel(
        f"[bold]Target:[/bold] Real Estate Sponsors\n"
        f"[bold]Max AUM:[/bold] ${max_aum:,.0f}",
        title="RE Sponsor Search",
    ))

    with ScraperOrchestrator(db_path=db) as orch:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Searching for RE sponsors...", total=None)
            firms = orch.search_re_sponsors(max_aum=max_aum, enrich=not no_enrich)
            progress.update(task, description=f"Found {len(firms)} RE sponsors")

        _display_results(firms)

        if export:
            _do_export(orch, export)


@cli.command()
@click.argument("url")
@click.pass_context
def scrape_site(ctx, url):
    """Scrape a specific company website for contacts.

    Example:
        pe-scraper scrape-site https://example-capital.com
    """
    db = ctx.obj["db"]

    console.print(f"[bold]Scraping:[/bold] {url}")

    with ScraperOrchestrator(db_path=db) as orch:
        firm = orch.enrich_from_website(url)
        if firm:
            orch.storage.save_firm(firm)
            _display_results([firm])
        else:
            console.print("[red]No contact information found.[/red]")


@cli.command()
@click.option("--format", "-f", "fmt",
              type=click.Choice(["csv", "json", "excel", "all"]),
              default="csv", help="Export format")
@click.pass_context
def export(ctx, fmt):
    """Export collected data to file.

    Example:
        pe-scraper export -f csv
        pe-scraper export -f all
    """
    db = ctx.obj["db"]

    with ScraperOrchestrator(db_path=db) as orch:
        _do_export(orch, fmt)


@cli.command()
@click.pass_context
def stats(ctx):
    """Show statistics about collected data."""
    db = ctx.obj["db"]

    with ScraperOrchestrator(db_path=db) as orch:
        s = orch.get_stats()

        table = Table(title="Database Statistics")
        table.add_column("Metric", style="bold")
        table.add_column("Value", justify="right")
        table.add_row("Total Firms", str(s["total_firms"]))
        table.add_row("Total Contacts", str(s["total_contacts"]))
        table.add_row("Verified Firms", str(s["verified_firms"]))
        table.add_row("Contacts with Email", str(s["contacts_with_email"]))
        table.add_row("Firms with Phone", str(s["firms_with_phone"]))
        console.print(table)


@cli.command()
@click.argument("query")
@click.pass_context
def lookup(ctx, query):
    """Look up firms already in the database.

    Example:
        pe-scraper lookup "blackstone"
    """
    db = ctx.obj["db"]

    with ScraperOrchestrator(db_path=db) as orch:
        firms_raw = orch.storage.search_firms(query)
        if not firms_raw:
            console.print(f"[yellow]No firms matching '{query}' in database.[/yellow]")
            return

        table = Table(title=f"Results for '{query}'")
        table.add_column("Name", style="bold")
        table.add_column("CRD")
        table.add_column("Type")
        table.add_column("Location")
        table.add_column("Phone")
        table.add_column("Contacts", justify="right")
        table.add_column("Verified")

        for f in firms_raw:
            location = f"{f.get('city', '')}, {f.get('state', '')}".strip(", ")
            contact_count = len(f.get("contacts", [])) if "contacts" in f else "?"
            table.add_row(
                f["name"],
                f.get("crd_number", ""),
                f.get("firm_type", ""),
                location,
                f.get("phone", ""),
                str(contact_count),
                f.get("verification_status", ""),
            )
        console.print(table)


def _display_results(firms: list) -> None:
    """Display firm results in a rich table."""
    if not firms:
        console.print("[yellow]No results found.[/yellow]")
        return

    table = Table(title=f"Found {len(firms)} Firms")
    table.add_column("#", justify="right", style="dim")
    table.add_column("Firm Name", style="bold cyan")
    table.add_column("Type")
    table.add_column("Size")
    table.add_column("Location")
    table.add_column("Phone")
    table.add_column("Contacts", justify="right")
    table.add_column("Sources")
    table.add_column("Verified")

    for i, firm in enumerate(firms[:50], 1):
        if hasattr(firm, "address"):
            location = f"{firm.address.city}, {firm.address.state}".strip(", ")
            contacts = str(len(firm.contacts))
            sources = ", ".join(s.value for s in firm.sources)
            verified = firm.verification_status.value
            phone = firm.phone
            ftype = firm.firm_type.value
            fsize = firm.firm_size.value
        else:
            location = f"{firm.get('city', '')}, {firm.get('state', '')}".strip(", ")
            contacts = str(len(firm.get("contacts", [])))
            sources = firm.get("sources", "")
            verified = firm.get("verification_status", "")
            phone = firm.get("phone", "")
            ftype = firm.get("firm_type", "")
            fsize = firm.get("firm_size", "")

        table.add_row(
            str(i), firm.name if hasattr(firm, "name") else firm["name"],
            ftype, fsize, location, phone, contacts, sources, verified,
        )

    console.print(table)

    if len(firms) > 50:
        console.print(f"[dim]... and {len(firms) - 50} more. Export to see all.[/dim]")


def _do_export(orch: ScraperOrchestrator, fmt: str) -> None:
    """Run exports in the requested format(s)."""
    if fmt in ("csv", "all"):
        path = orch.export_csv()
        console.print(f"[green]Exported to {path}[/green]")
    if fmt in ("json", "all"):
        path = orch.export_json()
        console.print(f"[green]Exported to {path}[/green]")
    if fmt in ("excel", "all"):
        try:
            path = orch.export_excel()
            console.print(f"[green]Exported to {path}[/green]")
        except ImportError:
            console.print("[yellow]Excel export requires: pip install openpyxl[/yellow]")


def main():
    cli(obj={})


if __name__ == "__main__":
    main()
