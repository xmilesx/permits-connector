"""Command line use without MCP:  python -m permits_connector search dc --address "1350 Pennsylvania Ave NW" """

import argparse
import json
import sys

from . import tools


def main(argv=None):
    ap = argparse.ArgumentParser(prog="permits_connector")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--address"); p.add_argument("--zip-code"); p.add_argument("--area")
        p.add_argument("--permit-type"); p.add_argument("--date-from"); p.add_argument("--date-to")

    s = sub.add_parser("search"); s.add_argument("city"); common(s); s.add_argument("--limit", type=int, default=10)
    t = sub.add_parser("status"); t.add_argument("permit_id"); t.add_argument("--city")
    a = sub.add_parser("times"); a.add_argument("city"); common(a); a.add_argument("--months-back", type=int, default=24)
    c = sub.add_parser("counts"); c.add_argument("city"); common(c); c.add_argument("--granularity", default="month")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "search":
            out = tools.search_permits(args.city, args.address, args.zip_code, args.area, args.permit_type,
                                       args.date_from, args.date_to, args.limit)
        elif args.cmd == "status":
            out = tools.permit_status(args.permit_id, args.city)
        elif args.cmd == "times":
            out = tools.approval_times(args.city, args.permit_type, args.address, args.zip_code, args.area,
                                       args.months_back, args.date_from, args.date_to)
        else:
            out = tools.permit_counts(args.city, args.granularity, args.permit_type, args.address, args.zip_code,
                                      args.area, args.date_from, args.date_to)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
