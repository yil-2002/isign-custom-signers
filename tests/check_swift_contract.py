"""Compile/run only the exact patched Foundation URL computation on macOS CLT."""
from pathlib import Path
import os
import sys
import subprocess
import tempfile
from urllib.parse import parse_qs, urlsplit
root=Path(__file__).parent.parent
for name,folder in [("Feather","Feather"),("KSign","Ksign")]:
    if len(sys.argv) > 1 and name != sys.argv[1]: continue
    source_root=Path(sys.argv[2]) if len(sys.argv)>2 else root/"upstream"/name
    text=(source_root/folder/"Backend/Server/ServerInstaller+Compute.swift").read_text()
    start=text.index("\tvar externalServerLink: String {")
    end=text.index("\n\tvar iTunesLink: String", start)
    fragment=text[start:end]
    program='''import Foundation
struct AppInfo { let identifier: String?; let name: String?; let version: String? }
struct ServerInstaller {
let app = AppInfo(identifier:"uz.isign.demo", name:"A & B + 100% O‘rnatish 🧪", version:"1.2+3")
let payloadEndpoint = URL(string:"http://127.0.0.1:4567/1234.ipa")!
'''+fragment+'''
}
print(ServerInstaller().externalServerLink)
'''
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"check.swift"; path.write_text(program)
        args=["swift"]
        if os.environ.get("ISIGN_SWIFT_SDK"): args += ["-sdk",os.environ["ISIGN_SWIFT_SDK"]]
        output=subprocess.check_output(args+[str(path)],text=True).strip()
    # one decode of outer itms-services parameter, then inner query parsing
    url=parse_qs("url="+output)["url"][0]
    fields=parse_qs(urlsplit(url).query)
    assert fields=={"bundleid":["uz.isign.demo"],"name":["A & B + 100% O‘rnatish 🧪"],"version":["1.2+3"],"fetchurl":["http://127.0.0.1:4567/1234.ipa"]}
    print(name, "Foundation URL encoding PASS")
