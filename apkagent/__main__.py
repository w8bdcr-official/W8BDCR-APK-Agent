# -*- coding: utf-8 -*-
"""W8BDCR APK Agent — Termux CLI.

Usage:
    w8apk audit app.apk [-o report.md] [--json out.json] [--no-ai]
    python3 -m apkagent audit app.apk

Only audit your OWN APK or one you have written permission for.
"""

import argparse
import json
import sys

from . import __version__
from .ai import ai_summary
from .analyze import AuditError, analyze
from .report import build_report


def cmd_audit(args):
    try:
        data = analyze(args.apk)
    except AuditError as e:
        print("❌ %s" % e, file=sys.stderr)
        return 2

    ai_text = None
    if not args.no_ai:
        ai_text = ai_summary(
            data, url=args.ai_url, model=args.ai_model, key=args.ai_key
        )
    report = build_report(data, ai_text=ai_text)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
        print("✅ রিপোর্ট লেখা হয়েছে: %s" % args.out)
    else:
        print(report)

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print("✅ JSON লেখা হয়েছে: %s" % args.json)

    risk = data["risk"]
    print(
        "📊 সারাংশ: %s | ঝুঁকি: %s | অনুমতি: %d | খোলা কম্পোনেন্ট: %d | "
        "ট্র্যাকার: %d | সিক্রেট: %d"
        % (
            data.get("app_name") or data["file"],
            risk["level"],
            len(data["permissions"]),
            len([c for c in data["components"] if c["exported"]]),
            len(data["trackers"]),
            len(data["secrets"]),
        )
    )
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="w8apk",
        description="W8BDCR APK Agent — নিজের APK-র বাংলা অডিট রিপোর্ট (Termux)।",
    )
    parser.add_argument("--version", action="store_true", help="ভার্সন দেখান")
    sub = parser.add_subparsers(dest="cmd")

    p_audit = sub.add_parser("audit", help="একটি APK অডিট করুন")
    p_audit.add_argument("apk", help=".apk ফাইলের পথ")
    p_audit.add_argument("-o", "--out", help="রিপোর্ট ফাইলের পথ (.md)")
    p_audit.add_argument("--json", help="JSON আউটপুটের পথ")
    p_audit.add_argument("--no-ai", action="store_true", help="AI ব্যাখ্যা ছাড়া")
    p_audit.add_argument("--ai-url", help="OmniRoute গেটওয়ে URL (ডিফল্ট localhost:20128)")
    p_audit.add_argument("--ai-model", help="AI মডেল (ডিফল্ট auto)")
    p_audit.add_argument("--ai-key", help="AI API কি (ডিফল্ট env W8APK_AI_KEY)")

    args = parser.parse_args(argv)
    if args.version:
        print("W8BDCR APK Agent v%s" % __version__)
        return 0
    if args.cmd == "audit":
        return cmd_audit(args)
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
