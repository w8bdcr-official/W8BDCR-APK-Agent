# -*- coding: utf-8 -*-
"""W8BDCR APK Agent — Bangla markdown report builder."""

from .knowledge import RISK_BN

RISK_EMOJI = {"low": "🟢", "medium": "🟡", "high": "🔴"}


def _perm_table(permissions):
    if not permissions:
        return "_কোনো অনুমতি চাওয়া হয়নি।_\n"
    lines = ["| অনুমতি | ঝুঁকি | বাংলায় কী করে |", "|---|---|---|"]
    for p in permissions:
        short = p["name"].replace("android.permission.", "")
        lines.append(
            "| `%s` | %s %s | %s |"
            % (short, RISK_EMOJI[p["risk"]], RISK_BN[p["risk"]], p["bn"])
        )
    return "\n".join(lines) + "\n"


def _components_table(components):
    exported = [c for c in components if c["exported"]]
    if not exported:
        return "_বাইরে থেকে খোলা (exported) কোনো কম্পোনেন্ট নেই।_\n"
    lines = ["| ধরন | নাম |", "|---|---|"]
    for c in exported:
        lines.append("| %s | `%s` |" % (c["type"], c["name"]))
    return "\n".join(lines) + "\n"


def build_report(data, ai_text=None):
    """Build the full Bangla markdown report from analysis data."""
    risk = data["risk"]
    L = []
    L.append("# 🔍 APK অডিট রিপোর্ট — %s" % (data.get("app_name") or data["file"]))
    L.append("")
    L.append("> W8BDCR APK Agent দিয়ে তৈরি — শুধু স্থির বিশ্লেষণ (static audit)।")
    L.append("")
    L.append("## 📱 অ্যাপের তথ্য")
    L.append("")
    L.append("| বিষয় | তথ্য |")
    L.append("|---|---|")
    L.append("| অ্যাপের নাম | %s |" % (data.get("app_name") or "-"))
    L.append("| প্যাকেজ | `%s` |" % data.get("package"))
    L.append("| ভার্সন | %s (code %s) |" % (data.get("version_name"), data.get("version_code")))
    L.append("| Min SDK / Target SDK | %s / %s |" % (data.get("min_sdk"), data.get("target_sdk")))
    L.append("| মূল Activity | `%s` |" % (data.get("main_activity") or "-"))
    L.append("| ফাইলের সাইজ | %s |" % data.get("size_human"))
    L.append("| SHA-256 | `%s` |" % data.get("sha256"))
    L.append("")
    level = risk["level"]
    L.append("## ⚠️ সার্বিক ঝুঁকি: %s" % level)
    L.append("")
    if risk["reasons"]:
        L.append("কারণ: " + ", ".join(risk["reasons"]) + "।")
    else:
        L.append("এই স্থির বিশ্লেষণে ঝুঁকির মতো কিছু পাওয়া যায়নি।")
    L.append("")
    L.append(
        "_এই ঝুঁকি শুধু কোডের স্থির বিশ্লেষণের ভিত্তিতে আনুমানিক — অ্যাপ চালিয়ে "
        "দেখা হয়নি, তাই এটা চূড়ান্ত রায় নয়।_"
    )
    L.append("")
    if ai_text:
        L.append("## 🤖 AI ব্যাখ্যা (বাংলায়)")
        L.append("")
        L.append(ai_text)
        L.append("")
    else:
        L.append("## 🤖 AI ব্যাখ্যা")
        L.append("")
        L.append(
            "_AI ব্যাখ্যা পাওয়া যায়নি (OmniRoute গেটওয়ে বন্ধ বা নেটওয়ার্ক নেই) — "
            "নিচের লোকাল ব্যাখ্যাই ব্যবহার করা হয়েছে। গেটওয়ে চালু থাকলে পরের "
            "বার AI সারাংশ আসবে।_"
        )
        L.append("")
    L.append("## 🔑 অনুমতি (%dটি)" % len(data["permissions"]))
    L.append("")
    L.append(_perm_table(data["permissions"]))
    L.append("## 🚪 বাইরে থেকে খোলা কম্পোনেন্ট")
    L.append("")
    L.append(_components_table(data["components"]))
    L.append(
        "_খোলা কম্পোনেন্ট মানে অন্য অ্যাপ সেটা ডাকতে পারে — তাই বেশি খোলা "
        "কম্পোনেন্ট থাকলে সতর্ক থাকা ভালো।_"
    )
    L.append("")
    L.append("## 📡 ট্র্যাকার / বিজ্ঞাপন SDK (%dটি)" % len(data["trackers"]))
    L.append("")
    if data["trackers"]:
        for vendor, count in data["trackers"]:
            L.append("- **%s** — %d জায়গায়" % (vendor, count))
    else:
        L.append("_কোনো পরিচিত ট্র্যাকার/বিজ্ঞাপন SDK পাওয়া যায়নি।_")
    L.append("")
    L.append("## 🌐 অ্যাপটি যেসব সার্ভারে যায় (সবচেয়ে বেশি)")
    L.append("")
    if data["hosts"]:
        for host, count in data["hosts"][:20]:
            L.append("- `%s` — %d বার" % (host, count))
    else:
        L.append("_কোডে কোনো URL পাওয়া যায়নি।_")
    L.append("")
    L.append("## 🔐 কোডে লুকানো কি / সিক্রেট (%dটি)" % len(data["secrets"]))
    L.append("")
    if data["secrets"]:
        L.append(
            "_সতর্কতা: নিচে শুধু মাস্ক করা অংশ দেখানো হয়েছে — পুরো কি কখনো "
            "দেখানো হয় না। এই কিগুলো ফাঁস হলে বদলে ফেলতে হবে।_"
        )
        L.append("")
        for s in data["secrets"]:
            L.append("- **%s** — `%s`" % (s["kind"], s["masked"]))
    else:
        L.append("_পরিচিত ধরনের কোনো হার্ডকোডেড কি পাওয়া যায়নি।_")
    L.append("")
    L.append("## ✍️ সাইনিং সার্টিফিকেট")
    L.append("")
    if data["certificates"]:
        for c in data["certificates"]:
            L.append("- Subject: `%s`" % c["subject"])
            L.append("- Issuer: `%s`" % c["issuer"])
            L.append("- মেয়াদ: %s থেকে %s" % (c["not_before"], c["not_after"]))
            L.append("- SHA-256: `%s`" % c["sha256"])
    else:
        L.append("_সার্টিফিকেটের তথ্য পড়া যায়নি।_")
    if data["signature_files"]:
        L.append("")
        L.append("সাইনিং ফাইল: " + ", ".join("`%s`" % f for f in data["signature_files"]))
    L.append("")
    L.append("## 🔄 রিব্র্যান্ড রিপোর্ট (W8BDCR হিসেবে সাজাতে যা বদলাতে হবে)")
    L.append("")
    L.append("| কী বদলাতে হবে | এখন আছে | নতুন যা হবে |")
    L.append("|---|---|---|")
    for step in data["rebrand"]["steps"]:
        L.append("| %s | %s | %s |" % (step["what"], step["old"], step["new"]))
    if data["rebrand"]["brand_hosts"]:
        L.append("")
        L.append("পুরোনো ব্র্যান্ডের সার্ভার (কোডে পাওয়া গেছে):")
        for h in data["rebrand"]["brand_hosts"]:
            L.append("- `%s`" % h)
    L.append("")
    L.append("---")
    L.append("")
    L.append(
        "© 2026 W8BDCR — W8BDCR APK Agent | শুধু নিজের বা লিখিত অনুমতি পাওয়া "
        "APK অডিট করুন। অন্যের অ্যাপ ভেঙে প্রিমিয়াম বাইপাস করা বা কারো তথ্য "
        "চুরি করা এই টুলের কাজ নয়।"
    )
    L.append("")
    return "\n".join(L)
