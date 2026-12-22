import asyncio
import plistlib
from urllib.parse import urlencode
from fastapi import FastAPI
from backend.api.semilocal import router, PATH
app=FastAPI()
app.include_router(router)

async def get(params):
    sent=[]
    scope={"type":"http","asgi":{"version":"3.0"},"http_version":"1.1","method":"GET",
           "scheme":"https","path":PATH,"raw_path":PATH.encode(),"query_string":urlencode(params).encode(),
           "root_path":"","headers":[],"client":("127.0.0.1",1),"server":("example.test",443)}
    async def receive():
        return {"type":"http.request","body":b"","more_body":False}
    async def send(message):
        sent.append(message)
    await app(scope,receive,send)
    return sent[0]["status"], b"".join(m.get("body",b"") for m in sent)

async def main():
    params={"bundleid":"uz.isign.demo","name":"A & B <test>","version":"1.0","fetchurl":"http://127.0.0.1:4567/demo.ipa"}
    status,body=await get(params)
    assert status==200 and plistlib.loads(body)["items"][0]["metadata"]["title"]==params["name"]
    params["fetchurl"]="http://example.test:4567/demo.ipa"
    assert (await get(params))[0]==400
    print("API image ASGI smoke PASS")
asyncio.run(main())
