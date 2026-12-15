import json
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

CONFIG_PATH = "config/sites.json"
REPORT_PATH = "report.md"


def check_site(site, timeout):
    start = time.time()
    result = {
        "name": site["name"],
        "url": site["url"],
        "expected": site.get("expect_status", 200),
        "status": None,
        "ok": False,
        "latency_ms": None,
        "error": None,
    }
    try:
        req = urllib.request.Request(
            site["url"], headers={"User-Agent": "website-automation/1.0"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            result["status"] = resp.status
            result["ok"] = resp.status == result["expected"]
    except urllib.error.HTTPError as e:
        result["status"] = e.code
        result["error"] = f"HTTP {e.code}"
    except Exception as e:
        result["error"] = str(e)
    result["latency_ms"] = round((time.time() - start) * 1000)
    return result


def main():
    with open(CONFIG_PATH, encoding="utf-8") as f:
        config = json.load(f)

    timeout = config.get("timeout_seconds", 15)
    results = [check_site(s, timeout) for s in config["sites"]]

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [f"# Website Monitor Report — {now}", ""]
    lines.append("| Site | URL | Status | Latency | Result |")
    lines.append("|---|---|---|---|---|")
    for r in results:
        lines.append(
            f"| {r['name']} | {r['url']} | {r['status']} | "
            f"{r['latency_ms']} ms | {'✅ OK' if r['ok'] else '❌ FAIL'} |"
        )
    lines.append("")
    lines.append("## Details")
    for r in results:
        if not r["ok"]:
            lines.append(f"- **{r['name']}**: {r['error'] or 'status mismatch'}")

    report = "\n".join(lines)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)

    print(report)
    failed = [r for r in results if not r["ok"]]
    if failed:
        print(f"\n{len(failed)} site(s) failed.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
