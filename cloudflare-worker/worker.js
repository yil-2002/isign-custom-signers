const PATH = "/isign/semi-local/manifest.plist";
const KEYS = ["bundleid", "name", "version", "fetchurl"];
const HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"};
const BUNDLE = /^[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$/;
const IPA = /^http:\/\/(?:127\.0\.0\.1|localhost):([1-9][0-9]{0,4})\/([A-Za-z0-9._~-]+(?:\/[A-Za-z0-9._~-]+)*\.ipa)$/;
const xml = (value) => value.replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[c]));
const validText = (value, limit) => {
    const chars = Array.from(value);
    return chars.length > 0 && chars.length <= limit && chars.every(c => {
        const n = c.codePointAt(0);
        return (n >= 0x20 && n <= 0xD7FF) || (n >= 0xE000 && n <= 0xFFFD) || (n >= 0x10000 && n <= 0x10FFFF);
    });
};
const decode = (value) => decodeURIComponent(value.replace(/\+/g, " "));
export function manifest(raw) {
    if (!raw.length || raw.length > 4096 || /[^\x00-\x7f]/.test(raw)) throw new Error("invalid query");
    const pairs = raw.split("&");
    const values = new Map();
    if (pairs.length !== 4) throw new Error("invalid params");
    for (const pair of pairs) {
        const separator = pair.indexOf("=");
        if (separator === -1) throw new Error("invalid params");
        const key = decode(pair.slice(0, separator));
        if (!KEYS.includes(key) || values.has(key)) throw new Error("invalid params");
        values.set(key, decode(pair.slice(separator + 1)));
    }
    const [bundle, title, version, ipa] = KEYS.map(key => values.get(key));
    const match = IPA.exec(ipa);
    if (!match || Number(match[1]) > 65535 || match[0] !== ipa || ipa.length > 512 ||
        match[2].split("/").some(p => p === "." || p === "..") ||
        !BUNDLE.test(bundle) || (bundle.match(BUNDLE) || [])[0] !== bundle || bundle.length > 255 ||
        !validText(title, 200) || !validText(version, 64)) throw new Error("invalid params");
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict><key>items</key><array><dict><key>assets</key><array><dict><key>kind</key><string>software-package</string><key>url</key><string>' +
        xml(ipa) + '</string></dict></array><key>metadata</key><dict><key>bundle-identifier</key><string>' +
        xml(bundle) + '</string><key>bundle-version</key><string>' + xml(version) +
        '</string><key>kind</key><string>software</string><key>title</key><string>' + xml(title) +
        '</string></dict></dict></array></dict></plist>';
}
export default {
    fetch(request) {
        const url = new URL(request.url);
        if (url.pathname !== PATH) return new Response(null, {status: 404, headers: HEADERS});
        if (!["GET", "HEAD"].includes(request.method)) return new Response(null, {status: 405, headers: {...HEADERS, Allow: "GET, HEAD"}});
        try {
            const body = manifest(url.search.slice(1));
            return new Response(request.method === "HEAD" ? null : body, {headers: {...HEADERS, "Content-Type": "application/xml; charset=utf-8", "Content-Length": String(new TextEncoder().encode(body).length)}});
        } catch {
            return new Response(null, {status: 400, headers: HEADERS});
        }
    }
};
