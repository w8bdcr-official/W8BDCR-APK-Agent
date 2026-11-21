# -*- coding: utf-8 -*-
"""W8BDCR APK Agent — optional AI Bangla summary.

Tries the OmniRoute gateway on the phone (free Nemotron model). Any failure
— gateway down, no network, bad key, timeout — returns None and the caller
falls back to the local template text. The audit NEVER fails because the
AI is unreachable.
"""

import json
import os
import urllib.request
import urllib.error

DEFAULT_URL = "http://localhost:20128/v1/chat/completions"
DEFAULT_MODEL = "auto"
TIMEOUT = 8


def ai_summary(data, url=None, model=None, key=None, timeout=TIMEOUT):
    """Return a short Bangla AI summary string, or None on any failure."""
    url = url or os.environ.get("W8APK_AI_URL", DEFAULT_URL)
    model = model or os.environ.get("W8APK_AI_MODEL", DEFAULT_MODEL)
    key = key if key is not None else os.environ.get("W8APK_AI_KEY", "")

    facts = {
        "app": data.get("app_name"),
        "package": data.get("package"),
        "version": data.get("version_name"),
        "permissions": [p["name"] for p in data.get("permissions", [])],
        "high_risk_permissions": [
            p["name"] for p in data.get("permissions", []) if p["risk"] == "high"
        ],
        "exported_components": [
            c["name"] for c in data.get("components", []) if c["exported"]
        ],
        "trackers": [t[0] for t in data.get("trackers", [])],
        "secrets_found": len(data.get("secrets", [])),
        "risk_level": data.get("risk", {}).get("level"),
    }
    prompt = (
        "তুমি একজন অ্যান্ড্রয়েড নিরাপত্তা সহকারী। নিচের APK অডিটের তথ্য দেখে "
        "সাধারণ ব্যবহারকারীর জন্য ৬-৮ লাইনে সহজ বাংলায় সারাংশ লেখো: অ্যাপটি "
        "কী কী করতে পারে, কোন অনুমতিগুলো সতর্ক থাকার মতো, ট্র্যাকার থাকলে কী "
        "মানে, আর ব্যবহারকারী কী করলে নিরাপদ থাকবে। অতিরঞ্জন করো না, যা তথ্যে "
        "নেই তা বানিও না। তথ্য: " + json.dumps(facts, ensure_ascii=False)
    )
    payload = json.dumps(
        {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "তুমি সহজ বাংলায় অ্যান্ড্রয়েড নিরাপত্তা বোঝাও।",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 600,
        }
    ).encode("utf-8")

    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text = body["choices"][0]["message"]["content"].strip()
        return text or None
    except Exception:
        return None
