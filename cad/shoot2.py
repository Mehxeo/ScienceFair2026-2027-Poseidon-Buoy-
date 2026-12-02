import asyncio, threading, http.server, functools
from playwright.async_api import async_playwright
h=functools.partial(http.server.SimpleHTTPRequestHandler, directory="/home/claude/cad/site")
s=http.server.ThreadingHTTPServer(("127.0.0.1",8766),h); threading.Thread(target=s.serve_forever,daemon=True).start()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--use-gl=swiftshader","--enable-webgl","--ignore-gpu-blocklist"])
        pg=await b.new_page(viewport={"width":1200,"height":800}); logs=[]
        pg.on("console",lambda m: logs.append(m.type+": "+m.text)); pg.on("pageerror",lambda e: logs.append("ERR "+str(e)))
        await pg.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(body="", content_type="text/css"))
        await pg.goto("http://127.0.0.1:8766/index_inline.html"); await pg.wait_for_timeout(6000)
        await pg.screenshot(path="shots/inline_ok.png")
        print("fallback present:", await pg.evaluate("!!document.getElementById('fallback')"))
        # simulate no WebGL
        pg2=await b.new_page(viewport={"width":1200,"height":800})
        await pg2.add_init_script("HTMLCanvasElement.prototype.getContext=function(){return null}")
        await pg2.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(body="", content_type="text/css"))
        await pg2.goto("http://127.0.0.1:8766/index_inline.html"); await pg2.wait_for_timeout(3000)
        await pg2.screenshot(path="shots/inline_nogl.png")
        print("\n".join(l for l in logs if 'GL Driver' not in l)[-800:])
        await b.close()
asyncio.run(main())
