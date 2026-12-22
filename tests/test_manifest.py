from pathlib import Path
import importlib.util
import json
import plistlib
import subprocess
from urllib.parse import urlencode

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("semilocal", ROOT / "oracle-api/semilocal.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
app = FastAPI()
app.include_router(module.router)
client = TestClient(app)

BASE = dict(bundleid="uz.isign.demo", name="Demo & <Test> + 100% O‘rnatish 🧪", version="1.2<&", fetchurl="http://127.0.0.1:4567/fixture.ipa")
def query(**changes):
    return urlencode({**BASE, **changes})

def test_valid_and_escape():
    response = client.get(module.PATH + "?" + query())
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/xml; charset=utf-8"
    assert response.headers["cache-control"] == "no-store"
    assert b"&lt;Test&gt;" in response.content
    fields = plistlib.loads(response.content)["items"][0]
    assert fields["assets"] == [{"kind":"software-package","url": BASE["fetchurl"]}]
    assert fields["metadata"] == {"bundle-identifier":BASE["bundleid"],"bundle-version":BASE["version"],"kind":"software","title":BASE["name"]}
    head = client.head(module.PATH + "?" + query())
    assert head.status_code == 200 and not head.content and head.headers["content-length"] == str(len(response.content))

@pytest.mark.parametrize("ipa", [
    "https://127.0.0.1:4444/a.ipa", "http://127.0.0.1:0/a.ipa", "http://127.0.0.1:65536/a.ipa",
    "http://127.0.0.1/a.ipa", "http://10.0.0.1:4444/a.ipa", "http://127.0.0.1.evil.test:4444/a.ipa",
    "http://localhost@evil.test:4444/a.ipa", "http://evil.test@localhost:4444/a.ipa",
    "http://2130706433:4444/a.ipa", "http://[::1]:4444/a.ipa", "http://localhost:4444/a.ipa?x=1",
    "http://localhost:4444/a.ipa#x", "http://localhost:4444/../a.ipa", "http://localhost:4444/%2e%2e/a.ipa",
    "http://localhost:4444/a\\b.ipa", "http://localhost:4444/a.ipa\n", "http://localhost:4444/a",
])
def test_reject_url(ipa):
    assert client.get(module.PATH + "?" + query(fetchurl=ipa)).status_code == 400

@pytest.mark.parametrize("raw", [
    "", "bundleid=a.b", query()+"&name=duplicate", query()+"&icon=x",
    query(bundleid="bad<xml>"), query(name=""), query(name="\x00"), query(version="\x01"),
    query(name="x"*201), query(name="x"*4097), query().replace("Demo", "%FF"), query().replace("Demo","%XZ"),
])
def test_invalid(raw):
    assert client.get(module.PATH + "?" + raw).status_code == 400

def test_localhost():
    assert client.get(module.PATH + "?" + query(fetchurl="http://localhost:65535/test.ipa")).status_code == 200

def test_method():
    assert client.post(module.PATH + "?" + query()).status_code == 405

def test_cloudflare_parity():
    raw = [query(), query(fetchurl="http://localhost:1234/test.ipa"), query(fetchurl="http://1.2.3.4:1234/test.ipa"),
           query(name="</string><key>evil</key>"), query()+"&name=duplicate", query(version="\x00"),
           query(fetchurl="http://localhost:1234/../test.ipa"), query(fetchurl="http://localhost:65536/a.ipa")]
    script = """
import worker from './cloudflare-worker/worker.js';
const queries = JSON.parse(process.argv[1]);
for (const q of queries) {
 const r = worker.fetch(new Request('https://example.test/isign/semi-local/manifest.plist?' + q));
 console.log(JSON.stringify({status:r.status, body:await r.text(), type:r.headers.get('content-type'), cache:r.headers.get('cache-control')}));
}
"""
    output = subprocess.check_output(["node","--input-type=module","-e",script,json.dumps(raw)],cwd=ROOT,text=True)
    for request, line in zip(raw, output.splitlines(), strict=True):
        result = json.loads(line)
        response = client.get(module.PATH+"?"+request)
        assert result["status"] == response.status_code
        assert result["cache"] == "no-store"
        if response.status_code == 200:
            assert result["type"] == "application/xml; charset=utf-8"
            assert plistlib.loads(result["body"].encode()) == plistlib.loads(response.content)
