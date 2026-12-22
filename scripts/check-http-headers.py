#!/usr/bin/env python3
"""Check production HTTP response-header protections after an edge deployment."""
from urllib.request import Request, urlopen
import sys

BASE = "https://lrinfosec.com"
ROUTES = ("/", "/articles/", "/IncidentResponse/",
          "/articles/agent-approval-and-policy-evidence/")


def check(headers):
    problems = []
    directives = {}
    for value in headers.get_all("Content-Security-Policy", []):
        for part in value.split(";"):
            tokens = part.split()
            if tokens:
                directives.setdefault(tokens[0].lower(), set()).add(tuple(tokens[1:]))
    if ("'none'",) not in directives.get("frame-ancestors", set()):
        problems.append("missing CSP frame-ancestors 'none'")
    if ("'none'",) not in directives.get("object-src", set()):
        problems.append("missing CSP object-src 'none'")
    if ("'self'",) not in directives.get("base-uri", set()):
        problems.append("missing CSP base-uri 'self'")
    hsts = headers.get("Strict-Transport-Security", "")
    ages = [part.strip().partition("=")[2] for part in hsts.split(";")
            if part.strip().lower().startswith("max-age=")]
    if len(ages) != 1 or not ages[0].isdigit() or int(ages[0]) < 31536000:
        problems.append("HSTS max-age below one year or absent")
    if headers.get("X-Frame-Options", "").upper() != "DENY":
        problems.append("missing X-Frame-Options: DENY")
    if headers.get("X-Content-Type-Options", "").lower() != "nosniff":
        problems.append("missing X-Content-Type-Options: nosniff")
    if headers.get("Referrer-Policy", "").lower() != "strict-origin-when-cross-origin":
        problems.append("missing expected Referrer-Policy")
    permissions = headers.get("Permissions-Policy", "").replace(" ", "")
    if not all(f"{feature}=()" in permissions.split(",") for feature in ("camera", "microphone", "geolocation")):
        problems.append("missing camera, microphone or geolocation restrictions")
    return problems


def main():
    failed = False
    for route in ROUTES:
        try:
            request = Request(BASE + route, method="HEAD")
            with urlopen(request, timeout=15) as response:
                findings = check(response.headers)
                if response.status != 200 or response.url != BASE + route:
                    findings.append("unexpected status or final URL")
        except (OSError, ValueError) as error:
            findings = [f"request failed: {error}"]
        failed |= bool(findings)
        print(f"{route}: " + ("; ".join(findings) if findings else "PASS"))
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
