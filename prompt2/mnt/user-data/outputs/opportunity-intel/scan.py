"""
CLI entry point — runs a full scan and prints results to terminal.
Usage: python scan.py [--sources devfolio mlh] [--dry-run]

Add to crontab for automated scanning:
  0 */6 * * * cd /path/to/project && python scan.py >> logs/scan.log 2>&1
"""
import asyncio
import argparse
from app.services.database import init_db
from app.services.scanner import run_scan
from app.services.timeline import render_timeline_text, generate_timeline
from app.models.schemas import ScanRequest


async def main(sources: list[str], dry_run: bool):
    await init_db()

    print("━" * 60)
    print("  Opportunity Intelligence — Manual Scan")
    print("━" * 60)

    request = ScanRequest(
        sources=sources or [],
        dry_run=dry_run,
    )
    summary = await run_scan(request)

    print(f"\n📊 Scan Results")
    print(f"   Total found   : {summary.total_found}")
    print(f"   New this scan : {summary.new_this_scan}")
    print(f"   High priority : {summary.high_priority}")
    print(f"   Calendar sync : {summary.calendar_synced}")

    if summary.alerts:
        print(f"\n🔔 Alerts ({len(summary.alerts)})")
        for alert in summary.alerts:
            print(f"\n{alert}")

    if summary.opportunities:
        print(f"\n🏆 Top Opportunities This Scan")
        print("━" * 60)
        for opp in summary.opportunities[:10]:
            emoji = {"High": "🔴", "Medium": "🟡", "Low": "⚪"}.get(opp.priority.value, "")
            days  = f"  ⏰ {opp.days_until_deadline}d left" if opp.days_until_deadline is not None else ""
            print(f"\n{emoji} [{opp.priority_score}/100] {opp.title}")
            print(f"   Type    : {opp.type.value.replace('_', ' ').title()}")
            if opp.company:
                print(f"   Company : {opp.company} ({opp.company_type})")
            print(f"   Value   : {opp.selection_value}{days}")
            if opp.matched_skills:
                print(f"   Match   : {', '.join(opp.matched_skills[:4])}")
            print(f"   URL     : {opp.url}")
            if opp.calendar_event_id:
                print(f"   📅 Added to Google Calendar")

        print("\n" + "━" * 60)
        tl = generate_timeline(summary.opportunities)
        print(render_timeline_text(tl))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run an opportunity scan")
    parser.add_argument("--sources", nargs="*", help="devfolio unstop mlh yc community")
    parser.add_argument("--dry-run", action="store_true", help="Skip calendar sync")
    args = parser.parse_args()
    asyncio.run(main(args.sources or [], args.dry_run))
