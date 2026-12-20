from urllib.parse import urlsplit
import ipaddress
import tldextract

# Uses the suffix list bundled with the package, so no internet is needed
_extract = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)


def parse_link(raw):
    """Split a link into its parts. Returns a dictionary, or None if unusable."""
    raw = raw.strip()
    if not raw:
        return None

    # If the user typed no scheme (http/https), add one only so we can split it
    had_scheme = "://" in raw
    text = raw if had_scheme else "http://" + raw

    try:
        parts = urlsplit(text)
        host = parts.hostname
    except ValueError:
        return None

    if not host:
        return None

    # Is the host a raw IP address like 192.168.1.5?
    is_ip = False
    try:
        ipaddress.ip_address(host)
        is_ip = True
    except ValueError:
        pass

    if is_ip:
        domain = host
        subdomain = ""
    else:
        ext = _extract(host)
        domain = ext.domain + "." + ext.suffix if ext.suffix else ext.domain
        subdomain = ext.subdomain

    return {
        "original": raw,
        "had_scheme": had_scheme,
        "scheme": parts.scheme if had_scheme else "",
        "host": host,
        "is_ip": is_ip,
        "domain": domain,
        "subdomain": subdomain,
        "path": parts.path,
        "query": parts.query,
        "has_at_symbol": "@" in parts.netloc,
    }


if __name__ == "__main__":
    tests = [
        "https://login.example.com/verify?id=5",
        "http://192.168.1.5/login",
        "https://www.google.com@evil-site.com/home",
        "uni.edu.pk/admissions",
    ]
    for t in tests:
        print(t)
        print(parse_link(t))
        print()