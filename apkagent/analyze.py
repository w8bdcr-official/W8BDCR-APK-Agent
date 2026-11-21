# -*- coding: utf-8 -*-
"""W8BDCR APK Agent — static APK analysis (androguard).

Read-only: the APK is never modified, nothing is uploaded anywhere.
Secrets are only ever returned masked.
"""

import hashlib
import os
import re
from collections import Counter

try:
    from loguru import logger

    logger.remove()  # androguard is very chatty on stderr; keep output clean
except Exception:
    pass

from .knowledge import PERMISSIONS_BN, SECRET_PATTERNS, TRACKERS

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
URL_RE = re.compile(r"https?://([A-Za-z0-9.\-]+)", re.IGNORECASE)
MAX_HOSTS = 50
MAX_SECRETS = 20
# hosts that are not real servers the app talks to (XML namespaces, ...)
HOST_DENYLIST = {"schemas.android.com", "www.w3.org"}
# values that are obviously labels, not credentials
SECRET_DENYLIST = {
    "placeholder",
    "password",
    "yourpassword",
    "enterpassword",
    "changeme",
    "captured",
    "monitoring",
    "test123",
    "12345678",
    "qwerty",
    "abcdefgh",
    "password123",
    "example",
    "sample",
    "demo",
    "default",
    "secret123",
}


def _looks_secret(value):
    """True if a captured value looks like a real credential, not a label.

    Real hardcoded secrets are usually mixed-case/digits/symbols; plain
    dictionary words (placeholder, monitoring, ...) are not.
    """
    v = str(value)
    if len(v) < 8 or v.lower() in SECRET_DENYLIST:
        return False
    classes = 0
    if any(c.islower() for c in v):
        classes += 1
    if any(c.isupper() for c in v):
        classes += 1
    if any(c.isdigit() for c in v):
        classes += 1
    if any(c in "!@#$%^&*_-+." for c in v):
        classes += 1
    return classes >= 2


class AuditError(Exception):
    """Raised when the APK cannot be audited (not an APK, corrupt, ...)."""


def mask(value):
    """Mask a secret: show first 4 + last 2 chars only, never the full value."""
    value = str(value)
    if len(value) <= 6:
        return "•" * len(value)
    return value[:4] + "•" * (len(value) - 6) + value[-2:]


def _human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return "%.1f %s" % (n, unit)
        n /= 1024.0
    return "%.1f TB" % n


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _perm_info(full_name):
    """Bangla explanation + risk for one permission."""
    short = full_name.split(".")[-1]
    if short in PERMISSIONS_BN:
        bn, risk = PERMISSIONS_BN[short]
        return {"name": full_name, "bn": bn, "risk": risk, "known": True}
    if full_name.startswith("android.permission."):
        return {
            "name": full_name,
            "bn": "অ্যান্ড্রয়েডের একটি সাধারণ অনুমতি (এই তালিকায় বাংলা ব্যাখ্যা নেই)।",
            "risk": "low",
            "known": False,
        }
    return {
        "name": full_name,
        "bn": "এই অ্যাপের নিজের তৈরি কাস্টম অনুমতি।",
        "risk": "low",
        "known": False,
    }


def _exported_components(apk):
    """All manifest components with their exported status."""
    out = []
    try:
        root = apk.get_android_manifest_xml()
    except Exception:
        return out
    app = root.find("application")
    if app is None:
        return out
    target = 0
    try:
        target = int(apk.get_target_sdk_version() or 0)
    except Exception:
        target = 0
    for kind in ("activity", "activity-alias", "service", "receiver", "provider"):
        for el in app.findall(kind):
            name = el.get(ANDROID_NS + "name") or ""
            exp_attr = el.get(ANDROID_NS + "exported")
            has_filter = el.find("intent-filter") is not None
            if exp_attr == "true":
                exported, note = True, "exported=true"
            elif exp_attr == "false":
                exported, note = False, "exported=false"
            elif has_filter and target < 31:
                # Old SDK rule: intent-filter present => exported by default
                exported, note = True, "exported ঘোষণা নেই, intent-filter আছে (পুরোনো নিয়মে খোলা)"
            elif has_filter:
                exported, note = True, "exported ঘোষণা নেই, intent-filter আছে"
            else:
                exported, note = False, "exported নয়"
            out.append(
                {"type": kind, "name": name, "exported": exported, "note": note}
            )
    return out


def _certificates(apk):
    """Signing certificate info (subject/issuer/validity/fingerprint).

    androguard 4.x returns asn1crypto certificates; older paths returned
    cryptography objects — handle both with duck-typing.
    """
    certs = []
    try:
        raw_certs = list(apk.get_certificates() or [])
    except Exception:
        return certs
    for cert in raw_certs:
        try:
            subject = getattr(cert.subject, "human_friendly", None) or str(
                getattr(cert.subject, "native", cert.subject)
            )
            issuer = getattr(cert.issuer, "human_friendly", None) or str(
                getattr(cert.issuer, "native", cert.issuer)
            )
            not_before = getattr(
                cert, "not_valid_before_utc", None
            ) or getattr(cert, "not_valid_before", None)
            not_after = getattr(
                cert, "not_valid_after_utc", None
            ) or getattr(cert, "not_valid_after", None)
            fp = ""
            try:
                fp = cert.sha256.hex()  # asn1crypto: digest of the DER bytes
            except Exception:
                try:
                    from cryptography.hazmat.primitives import hashes

                    fp = cert.fingerprint(hashes.SHA256()).hex()
                except Exception:
                    try:
                        fp = hashlib.sha256(cert.dump()).hexdigest()
                    except Exception:
                        fp = ""
            certs.append(
                {
                    "subject": str(subject),
                    "issuer": str(issuer),
                    "serial": str(getattr(cert, "serial_number", "")),
                    "not_before": str(not_before.date())
                    if hasattr(not_before, "date")
                    else str(not_before or ""),
                    "not_after": str(not_after.date())
                    if hasattr(not_after, "date")
                    else str(not_after or ""),
                    "sha256": fp,
                }
            )
        except Exception:
            continue
    return certs


def _scan_text(text, hosts, trackers, secrets):
    """Scan one text blob for tracker hosts, URLs and secrets (masked only)."""
    if not text:
        return
    for line in text.splitlines():
        if len(line) < 4 or len(line) > 2000:
            continue
        low = line.lower()
        for sub, vendor in TRACKERS.items():
            if sub in low:
                trackers[vendor] = trackers.get(vendor, 0) + 1
                break
        m = URL_RE.search(line)
        if m:
            host = m.group(1).lower()
            # a real host has a dot (filters out fragments like "w8p")
            if "." in host and host not in HOST_DENYLIST and not host.endswith(".local"):
                hosts[host] += 1
        if len(secrets) < MAX_SECRETS:
            for label, pattern in SECRET_PATTERNS:
                mm = re.search(pattern, line)
                if mm:
                    val = mm.group(1) if mm.lastindex else mm.group(0)
                    # generic "key = value" patterns are noisy — only flag
                    # values that actually look like credentials
                    if "(assignment)" in label and not _looks_secret(val):
                        continue
                    secrets.append({"kind": label, "masked": mask(val)})
                    break


def _scan_dex_strings(apk):
    """Scan dex strings + text asset files for tracker hosts, URLs, secrets.

    Strings are examined one by one and discarded — nothing is uploaded,
    and secret values are only kept masked.
    """
    from androguard.core.dex import DEX

    hosts = Counter()
    trackers = {}
    secrets = []
    total_strings = 0
    dex_count = 0
    try:
        dex_list = list(apk.get_all_dex())
    except Exception:
        dex_list = []
    for dex_bytes in dex_list:
        dex_count += 1
        try:
            dex = DEX(dex_bytes)
        except Exception:
            continue
        try:
            strings = dex.get_strings()
        except Exception:
            continue
        for s in strings:
            if not isinstance(s, str):
                continue
            total_strings += 1
            if len(s) < 4 or len(s) > 500:
                continue
            _scan_text(s, hosts, trackers, secrets)
    # Text files inside the APK (WebView apps keep URLs in assets, not dex)
    try:
        files = apk.get_files()
    except Exception:
        files = []
    for name in files:
        lname = name.lower()
        try:
            if lname == "resources.arsc":
                raw = apk.get_file(name)
                _scan_text(
                    raw.decode("utf-16-le", errors="ignore"),
                    hosts,
                    trackers,
                    secrets,
                )
            elif lname.endswith(
                (".html", ".htm", ".js", ".json", ".xml", ".txt", ".css")
            ):
                raw = apk.get_file(name)
                if len(raw) > 2 * 1024 * 1024:
                    continue
                _scan_text(
                    raw.decode("utf-8", errors="ignore"), hosts, trackers, secrets
                )
        except Exception:
            continue
    return {
        "dex_count": dex_count,
        "string_count": total_strings,
        "hosts": hosts.most_common(MAX_HOSTS),
        "trackers": sorted(trackers.items(), key=lambda kv: -kv[1]),
        "secrets": secrets,
    }


def _rebrand_check(data):
    """What must change to rebrand this APK as W8BDCR."""
    pkg = data["package"] or ""
    label = data["app_name"] or ""
    steps = []
    steps.append(
        {
            "what": "প্যাকেজের নাম",
            "old": pkg,
            "new": "com.w8bdcr.<app> — নিজের প্যাকেজ নাম দিন",
        }
    )
    if label:
        steps.append(
            {"what": "অ্যাপের নাম (label)", "old": label, "new": "W8BDCR <নাম>"}
        )
    # brand tokens from package + label
    tokens = set()
    for part in pkg.split("."):
        if part not in ("com", "org", "net", "android") and len(part) > 2:
            tokens.add(part.lower())
    for word in re.split(r"[^A-Za-z0-9]+", label):
        if len(word) > 2:
            tokens.add(word.lower())
    brand_hosts = []
    for host, _count in data["hosts"]:
        if any(tok in host for tok in tokens):
            brand_hosts.append(host)
    steps.append(
        {
            "what": "নিজের সাইনিং কি",
            "old": "আগের ডেভেলপারের সার্টিফিকেট",
            "new": "নিজের keystore দিয়ে আবার সাইন করতে হবে — আগের সার্টিফিকেট ব্যবহার করা যাবে না",
        }
    )
    if data["trackers"]:
        steps.append(
            {
                "what": "ট্র্যাকার / বিজ্ঞাপন SDK",
                "old": "%dটি ট্র্যাকার পাওয়া গেছে" % len(data["trackers"]),
                "new": "রেখে দিলে ওদের সার্ভারে তথ্য যাবে — রাখবেন নাকি সরাবেন, সিদ্ধান্ত নিন",
            }
        )
    return {"steps": steps, "brand_hosts": sorted(set(brand_hosts))}


def _risk(data):
    """Simple static-audit risk score (approximate, never a guarantee)."""
    score = 0
    reasons = []
    high_perms = [p for p in data["permissions"] if p["risk"] == "high"]
    med_perms = [p for p in data["permissions"] if p["risk"] == "medium"]
    score += 3 * len(high_perms) + 1 * len(med_perms)
    if high_perms:
        reasons.append("বেশি ঝুঁকির অনুমতি %dটি" % len(high_perms))
    exported = [c for c in data["components"] if c["exported"]]
    score += 2 * len(exported)
    if exported:
        reasons.append("বাইরে থেকে খোলা কম্পোনেন্ট %dটি" % len(exported))
    score += 1 * len(data["trackers"])
    if data["trackers"]:
        reasons.append("ট্র্যাকার/বিজ্ঞাপন SDK %dটি" % len(data["trackers"]))
    score += 5 * len(data["secrets"])
    if data["secrets"]:
        reasons.append("কোডে লুকানো কি/সিক্রেট %dটি পাওয়া গেছে" % len(data["secrets"]))
    if score <= 3:
        level = "কম"
    elif score <= 9:
        level = "মাঝারি"
    else:
        level = "বেশি"
    return {"score": score, "level": level, "reasons": reasons}


def analyze(apk_path):
    """Run the full static audit. Returns a plain dict (JSON-safe)."""
    if not os.path.isfile(apk_path):
        raise AuditError("ফাইল পাওয়া যায়নি: %s" % apk_path)
    if not apk_path.lower().endswith(".apk"):
        raise AuditError("এটা .apk ফাইল নয়: %s" % apk_path)
    try:
        from androguard.core.apk import APK

        apk = APK(apk_path)
    except Exception as e:
        raise AuditError("APK পড়া যায়নি (ফাইলটি ভাঙা বা APK নয়): %s" % e)

    data = {
        "file": os.path.basename(apk_path),
        "path": apk_path,
        "size": os.path.getsize(apk_path),
        "size_human": _human_size(os.path.getsize(apk_path)),
        "sha256": _sha256(apk_path),
    }
    try:
        data["app_name"] = apk.get_app_name() or ""
    except Exception:
        data["app_name"] = ""
    try:
        data["package"] = apk.get_package() or ""
    except Exception:
        data["package"] = ""
    try:
        data["version_name"] = apk.get_androidversion_name() or ""
    except Exception:
        data["version_name"] = ""
    try:
        data["version_code"] = apk.get_androidversion_code() or ""
    except Exception:
        data["version_code"] = ""
    try:
        data["min_sdk"] = apk.get_min_sdk_version() or ""
    except Exception:
        data["min_sdk"] = ""
    try:
        data["target_sdk"] = apk.get_target_sdk_version() or ""
    except Exception:
        data["target_sdk"] = ""
    try:
        data["compile_sdk"] = apk.get_compile_sdk_version() or ""
    except Exception:
        data["compile_sdk"] = ""
    try:
        data["main_activity"] = apk.get_main_activity() or ""
    except Exception:
        data["main_activity"] = ""
    try:
        data["permissions"] = [_perm_info(p) for p in apk.get_permissions()]
    except Exception:
        data["permissions"] = []
    data["components"] = _exported_components(apk)
    try:
        data["signature_files"] = sorted(apk.get_signature_names())
    except Exception:
        data["signature_files"] = []
    data["certificates"] = _certificates(apk)
    scan = _scan_dex_strings(apk)
    data.update(scan)
    data["rebrand"] = _rebrand_check(data)
    data["risk"] = _risk(data)
    return data
