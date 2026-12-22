"""Stateless manifest for Feather/KSign. No outbound requests or persistent data."""
import plistlib
import re
from urllib.parse import parse_qsl

from fastapi import APIRouter, Request, Response

PATH = "/isign/semi-local/manifest.plist"
router = APIRouter()
PARAMS = {"bundleid", "name", "version", "fetchurl"}
HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
BUNDLE = re.compile(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", re.ASCII)
IPA = re.compile(r"http://(?:127\.0\.0\.1|localhost):([1-9][0-9]{0,4})/([A-Za-z0-9._~-]+(?:/[A-Za-z0-9._~-]+)*\.ipa)", re.ASCII)


def xml_text(value, limit):
    return 0 < len(value) <= limit and all(
        0x20 <= ord(c) <= 0xD7FF or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF
        for c in value
    )


def manifest(query: bytes) -> bytes:
    if not 0 < len(query) <= 4096:
        raise ValueError("invalid query")
    raw = query.decode("ascii")
    if re.search(r"%(?![0-9A-Fa-f]{2})", raw):
        raise ValueError("invalid encoding")
    pairs = parse_qsl(raw, keep_blank_values=True, strict_parsing=True, encoding="utf-8", errors="strict", max_num_fields=4)
    values = dict(pairs)
    if len(pairs) != 4 or set(values) != PARAMS:
        raise ValueError("invalid parameters")
    bundle, title, version, ipa = (values[name] for name in ("bundleid", "name", "version", "fetchurl"))
    match = IPA.fullmatch(ipa)
    if (not match or int(match[1]) > 65535 or any(piece in (".", "..") for piece in match[2].split("/"))
            or len(ipa) > 512 or len(bundle) > 255 or not BUNDLE.fullmatch(bundle)
            or not xml_text(title, 200) or not xml_text(version, 64)):
        raise ValueError("invalid parameters")
    return plistlib.dumps({"items": [{"assets": [{"kind": "software-package", "url": ipa}],
        "metadata": {"bundle-identifier": bundle, "bundle-version": version, "kind": "software", "title": title}}]},
        fmt=plistlib.FMT_XML, sort_keys=False)


@router.api_route(PATH, methods=["GET", "HEAD"], include_in_schema=False)
async def semi_local(request: Request) -> Response:
    try:
        body = manifest(request.scope["query_string"])
    except (ValueError, UnicodeError):
        return Response(status_code=400, headers=HEADERS)
    headers = {**HEADERS, "Content-Length": str(len(body))}
    return Response(body if request.method == "GET" else b"", media_type="application/xml; charset=utf-8", headers=headers)
