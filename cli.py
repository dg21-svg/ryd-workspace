#!/usr/bin/env python3
import argparse
import sys
from db import *
from scraper import search_person, search_identifier
from reports import report_person_summary, report_broker_coverage, report_identifier_status, report_csv_listings, report_action_items

def cmd_list_people(args):
    people = list_people(active_only=not args.all)
    for p in people:
        status = "active" if p["active"] else "inactive"
        print(f"[{p['id']}] {p['legal_name']} ({p['residency_country']}) - {status}")
        if args.verbose:
            print(f"    Timezone: {p['timezone']}, Mode: {p['anonymity_mode']}")

def cmd_list_brokers(args):
    brokers = list_brokers()
    for b in brokers:
        print(f"[{b['id']}] {b['name']} ({b['operator_region']})")
        if b['optout_url']:
            print(f"    Optout: {b['optout_url']}")

def cmd_list_listings(args):
    listings = list_listings(person_id=args.person_id if args.person_id else None)
    for l in listings:
        print(f"[{l['id']}] {l['legal_name']} @ {l['broker_name'] or 'Unknown'} - {l['status']}")
        if l['url']:
            print(f"    URL: {l['url']}")
        if l['pii_shown']:
            print(f"    PII: {l['pii_shown']}")

def cmd_add_person(args):
    person_id = add_person(args.name, args.country, args.region, args.timezone)
    print(f"Added person #{person_id}: {args.name}")

def cmd_add_identifier(args):
    add_identifier(args.person_id, args.kind, args.value)
    print(f"Added {args.kind}: {args.value}")

def cmd_summary(args):
    summary = get_summary(args.person_id)
    if not summary["person"]:
        print(f"Person #{args.person_id} not found")
        return
    p = summary["person"]
    print(f"\n{p['legal_name']} (ID: {p['id']})")
    print(f"  Country: {p['residency_country']}, Region: {p['residency_region']}")
    print(f"  Timezone: {p['timezone']}, Mode: {p['anonymity_mode']}")
    print(f"\nIdentifiers ({len(summary['identifiers'])})")
    for i in summary["identifiers"]:
        print(f"  {i['kind']}: {i['value']}")
    print(f"\nListings: {summary['listings_total']} found, {summary['listings_resolved']} resolved")
    for l in summary["listings"]:
        print(f"  [{l['status']}] {l['broker_name'] or 'Unknown'}: {l['url']}")

def cmd_resolve(args):
    update_listing_status(args.listing_id, 'resolved')
    print(f"Marked listing #{args.listing_id} as resolved")

def cmd_scan(args):
    search_person(args.person_id)

def cmd_scan_id(args):
    search_identifier(args.person_id, args.identifier_id)

def cmd_report_person(args):
    print(report_person_summary(args.person_id))

def cmd_report_brokers(args):
    print(report_broker_coverage())

def cmd_report_identifiers(args):
    print(report_identifier_status())

def cmd_report_csv(args):
    csv_data = report_csv_listings(person_id=args.person_id if args.person_id else None)
    if args.output:
        with open(args.output, 'w') as f:
            f.write(csv_data)
        print(f"Exported to {args.output}")
    else:
        print(csv_data)

def cmd_report_actions(args):
    print(report_action_items())

def main():
    parser = argparse.ArgumentParser(description="Takedown request tracker")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # List people
    list_people_parser = subparsers.add_parser("people", help="List people")
    list_people_parser.add_argument("--all", action="store_true", help="Include inactive")
    list_people_parser.add_argument("-v", "--verbose", action="store_true")
    list_people_parser.set_defaults(func=cmd_list_people)

    # List brokers
    list_brokers_parser = subparsers.add_parser("brokers", help="List data brokers")
    list_brokers_parser.set_defaults(func=cmd_list_brokers)

    # List listings
    list_listings_parser = subparsers.add_parser("listings", help="List PII listings")
    list_listings_parser.add_argument("-p", "--person-id", type=int, help="Filter by person")
    list_listings_parser.set_defaults(func=cmd_list_listings)

    # Add person
    add_person_parser = subparsers.add_parser("add-person", help="Add a person")
    add_person_parser.add_argument("name", help="Legal name")
    add_person_parser.add_argument("country", help="Residency country (ISO 2)")
    add_person_parser.add_argument("--region", help="Residency region/state")
    add_person_parser.add_argument("--timezone", default="UTC", help="Timezone (default: UTC)")
    add_person_parser.set_defaults(func=cmd_add_person)

    # Add identifier
    add_id_parser = subparsers.add_parser("add-id", help="Add identifier to person")
    add_id_parser.add_argument("person_id", type=int)
    add_id_parser.add_argument("kind", choices=["email", "phone", "ssn", "address", "dob"])
    add_id_parser.add_argument("value")
    add_id_parser.set_defaults(func=cmd_add_identifier)

    # Summary
    summary_parser = subparsers.add_parser("summary", help="Person summary with all data")
    summary_parser.add_argument("person_id", type=int)
    summary_parser.set_defaults(func=cmd_summary)

    # Resolve
    resolve_parser = subparsers.add_parser("resolve", help="Mark listing as resolved")
    resolve_parser.add_argument("listing_id", type=int)
    resolve_parser.set_defaults(func=cmd_resolve)

    # Scan person
    scan_parser = subparsers.add_parser("scan", help="Search person across data brokers")
    scan_parser.add_argument("person_id", type=int)
    scan_parser.set_defaults(func=cmd_scan)

    # Scan identifier
    scan_id_parser = subparsers.add_parser("scan-id", help="Search single identifier")
    scan_id_parser.add_argument("person_id", type=int)
    scan_id_parser.add_argument("identifier_id", type=int)
    scan_id_parser.set_defaults(func=cmd_scan_id)

    # Report: person summary
    report_person_parser = subparsers.add_parser("report-person", help="Detailed report for one person")
    report_person_parser.add_argument("person_id", type=int)
    report_person_parser.set_defaults(func=cmd_report_person)

    # Report: broker coverage
    report_brokers_parser = subparsers.add_parser("report-brokers", help="Broker coverage stats")
    report_brokers_parser.set_defaults(func=cmd_report_brokers)

    # Report: identifier status
    report_ids_parser = subparsers.add_parser("report-ids", help="Identifier exposure by broker")
    report_ids_parser.set_defaults(func=cmd_report_identifiers)

    # Report: CSV export
    report_csv_parser = subparsers.add_parser("report-csv", help="Export listings as CSV")
    report_csv_parser.add_argument("-p", "--person-id", type=int, help="Filter by person")
    report_csv_parser.add_argument("-o", "--output", help="Output file (default: stdout)")
    report_csv_parser.set_defaults(func=cmd_report_csv)

    # Report: action items
    report_actions_parser = subparsers.add_parser("report-actions", help="Pending actions (unfiled/unresolved)")
    report_actions_parser.set_defaults(func=cmd_report_actions)

    args = parser.parse_args()
    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
