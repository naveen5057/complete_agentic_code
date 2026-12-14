import argparse
from pathlib import Path
import json


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("ingest")
    p.add_argument("pdf", type=Path)
    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("--k", type=int, default=5)
    args = parser.parse_args()
    if args.command == "ingest":
        from app.ingestion.service import ingest

        ingest(args.pdf)
    else:
        from app.retrieval.service import retrieve

        print(json.dumps(retrieve(args.query, k=args.k), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
