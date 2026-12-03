<p align="center">
  <a href="https://github.com/w8bdcr-official/W8BDCR-APK-Agent"><img src="assets/logo.png" width="120" alt="W8BDCR APK Agent Logo" /></a>
</p>

<h1 align="center">W8BDCR APK Agent</h1>

<p align="center">Audit your own APK on Termux — and get the report in Bangla.</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-06b6d4.svg" alt="License: MIT" /></a>
  <a href="#"><img src="https://img.shields.io/badge/Termux-Ready-06b6d4.svg" alt="Termux Ready" /></a>
  <a href="#"><img src="https://img.shields.io/badge/Python-3.10+-06b6d4.svg" alt="Python 3.10+" /></a>
  <a href="#"><img src="https://img.shields.io/badge/Report-Bangla-06b6d4.svg" alt="Bangla Report" /></a>
</p>

## Quick start ⚡

```bash
[ -d W8BDCR-APK-Agent ] || git clone https://github.com/w8bdcr-official/W8BDCR-APK-Agent.git && cd W8BDCR-APK-Agent && bash install.sh
```

```bash
w8apk audit MyApp.apk -o report.md
```

```bash
w8apk audit MyApp.apk --no-ai -o report.md
```

## What it does

W8BDCR APK Agent is a Termux CLI agent that audits an APK and writes a
plain-Bangla report — no PC, no card, no Java needed. Point it at your own
APK and it tells you, in Bangla:

- App and package info, version, target SDK
- Every permission — with a plain Bangla explanation of what it lets the app do
- Exported components (activities, services, receivers, providers)
- Tracker and ad SDKs found in the code
- Hardcoded keys/secrets — flagged, never printed in full
- Signing certificate info
- A rebrand report — every place where name, package and links must change
  to rebrand the app as W8BDCR

## Example

```bash
w8apk audit W8BDCR-BloodBox-v3.0.apk -o report.md --json report.json
```

Output:

```text
✅ রিপোর্ট লেখা হয়েছে: report.md
📊 সারাংশ: W8BDCR Blood Box | ঝুঁকি: কম | অনুমতি: 1 | খোলা কম্পোনেন্ট: 1 | ট্র্যাকার: 0 | সিক্রেট: 0
```

## How it works

1. **Parse** — the APK is opened with [androguard](https://github.com/androguard/androguard)
   (pure Python, no Java, no apktool/jadx needed). The manifest, dex strings
   and signing certificates are read straight from the file.
2. **Analyze** — permissions are matched against a Bangla knowledge base,
   dex strings are scanned for known tracker/ad SDK hosts, URLs and
   hardcoded-secret patterns. Secrets are only ever shown masked.
3. **Explain** — if the OmniRoute gateway is up on your phone
   (`http://localhost:20128`, free Nemotron model), an AI summary in Bangla
   is added. If the gateway is down, the report still works — a local
   template explanation is used instead. The audit never fails because
   the AI is unreachable.
4. **Report** — a Bangla Markdown report (and optional JSON) is written.

## What the report contains

| Section | What you learn |
|---|---|
| App info | Name, package, version, SDK levels, file hash |
| Risk | Low / medium / high, with reasons |
| AI summary | Bangla summary when the gateway is up |
| Permissions | Each permission in plain Bangla + risk level |
| Exported components | What other apps can call from outside |
| Trackers | Known tracker/ad SDKs found in the code |
| URLs | Servers the app talks to (most frequent first) |
| Secrets | Flagged + masked — full values are never shown |
| Certificate | Who signed it, validity, SHA-256 fingerprint |
| Rebrand report | Package, label, brand hosts, re-signing steps |

## AI or no AI

The agent works fully without AI. To use the AI summary, run the OmniRoute
gateway on your phone first (it serves the free Nemotron model at
`http://localhost:20128`). Override with env vars:

```bash
W8APK_AI_URL=http://localhost:20128/v1/chat/completions w8apk audit app.apk -o report.md
```

```bash
W8APK_AI_MODEL=auto w8apk audit app.apk -o report.md
```

## Boundaries

- Audit **only your own APK** or one you have written permission for.
- Never crack a premium/paid APK, never bypass protections, never spy on
  other people. This is a defensive, own-app audit tool.
- The report is a static audit — the app is not run. It is an approximation,
  never a guarantee.

## Requirements

- Termux on Android (or any Linux with Python 3.10+)
- Internet connection (one time, for `pip install androguard`)
- No Java, no JDK, no PC needed

## Project layout

```text
W8BDCR-APK-Agent/
├── apkagent/           # the agent (analyze, ai, report, knowledge)
│   ├── __main__.py     # CLI entry
│   ├── analyze.py      # androguard parsing + dex scan
│   ├── ai.py           # OmniRoute call (optional, with fallback)
│   ├── report.py       # Bangla markdown report
│   └── knowledge.py    # Bangla permissions, trackers, secret patterns
├── w8apk                # launcher (w8apk audit ...)
├── install.sh           # installer
├── requirements.txt     # androguard==4.1.4
├── examples/            # real sample report (own APK)
└── assets/logo.png      # W8BDCR APK Agent logo
```

## Support

- Telegram — https://t.me/W8BDCR
- GitHub — https://github.com/w8bdcr-official

## License

W8BDCR APK Agent is [MIT licensed](LICENSE).

## 📊 Stars

[![Star History](https://api.star-history.com/svg?repos=w8bdcr-official/W8BDCR-APK-Agent&type=Date)](https://www.star-history.com/?repos=w8bdcr-official%2FW8BDCR-APK-Agent&type=date)

Star history chart for this repo — it fills in as people star it.

## 🌍 StarMapper

[![StarMapper](https://starmapper.bruniaux.com/api/map-image/w8bdcr-official/W8BDCR-APK-Agent)](https://starmapper.bruniaux.com/w8bdcr-official/W8BDCR-APK-Agent)

*W8BDCR's own StarMapper map — dots appear on the world map as people from around the world star this repo. The map is empty until the repo has stars.*
