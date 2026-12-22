# Static-site browser protections

Every exported page receives a per-page hash-based CSP before deployment. Required
Next.js bootstrap scripts are authorized by their exact SHA-256 hashes; arbitrary
inline code, evaluation, off-site scripts, plugins, forms, and embedded frames are
not permitted. Inline style attributes, where generated, use exact hashes rather
than broad unsafe-inline permission. Runtime navigation and diagrams are tested.
A referrer policy is supplied through document metadata.

The 22 December 2026 review confirmed HTTPS redirection and enforced HTTPS in
GitHub Pages settings. The root website and article responses did not include
HSTS, HTTP CSP, X-Frame-Options, or X-Content-Type-Options. The IncidentResponse
project path did return HSTS. GitHub Pages has no per-repository custom response
headers. HTML meta CSP
cannot enforce frame-ancestors. A repository file named `_headers` would not
activate those protections on this hosting platform, so none is presented as an
active control.

If a response-header-capable proxy/CDN is placed in front of the custom domain,
apply the following additional response headers without removing the per-page
meta CSP or allowing unsafe-inline/unsafe-eval:

```text
Content-Security-Policy: frame-ancestors 'none'; object-src 'none'; base-uri 'self'
Strict-Transport-Security: max-age=31536000
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
```

The HTTP CSP and per-page meta CSP are both enforced; the narrow header above
supplies the anti-framing control while each document retains its own script
hashes. A static global script-src header must not omit those hashes, since that
would block the framework bootstrap.

Verify actual production responses with `curl -I https://lrinfosec.com/` and
browser navigation tests before reporting these optional HTTP headers as enabled.
Changing DNS, proxy ownership, or paid hosting is a separate infrastructure step.

## Deployment plan and acceptance checks

The apex domain currently uses GoDaddy authoritative nameservers and GitHub Pages
origin addresses. A configurable HTTPS edge proxy is required to apply the
headers above. Cloudflare Response Header Transform Rules are one supported option;
the domain's DNS records must be proxied through Cloudflare for the rules to apply.
Retain GitHub Pages as the origin, preserve all existing DNS records, and use
Full (strict) TLS so the edge verifies the origin certificate. Verify edge TLS,
apex and www redirects, article and framework routes, and release verification
before completing a DNS cutover. Start HSTS without includeSubDomains or preload
until the HTTPS status of other subdomains has been verified.

After an authorized edge deployment, run `python3 scripts/check-http-headers.py`.
The check covers the homepage, article index, framework and a published article.
It exits nonzero if the expected response headers are absent or weak. Until the
edge is deployed, a failing result is expected and the existing meta-CSP checks
remain mandatory.
