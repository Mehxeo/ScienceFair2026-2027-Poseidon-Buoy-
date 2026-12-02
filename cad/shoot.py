"""Screenshot the viewer in headless Chrome, serving CDN scripts from a local copy."""
import sys, asyncio, threading, http.server, functools, os
from playwright.async_api import async_playwright

SITE = "/home/claude/cad/site"
VEND = "/home/claude/vendor/package"
OUT = sys.argv[1]
SHOTS = sys.argv[2].split(",") if len(sys.argv) > 2 else ["iso"]

handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)
httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome",
                                    args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        pg = await b.new_page(viewport={"width": 1400, "height": 860})
        logs = []
        pg.on("console", lambda m: logs.append(m.text))
        pg.on("pageerror", lambda e: logs.append("ERR " + str(e)))

        async def route(r):
            u = r.request.url
            rel = u.split("three@0.128.0/")[1]
            await r.fulfill(path=os.path.join(VEND, rel), content_type="application/javascript")
        await pg.route("https://cdn.jsdelivr.net/**", route)
        await pg.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(body="", content_type="text/css"))
        await pg.goto("http://127.0.0.1:8765/index.html")
        await pg.wait_for_timeout(5000)
        for v in SHOTS:
            if v.startswith("sel:"):
                await pg.click(f"li button[data-id='{v[4:]}']")
            elif v == "xray":
                await pg.click("#xray")
            else:
                await pg.click(f"[data-v='{v}']")
            await pg.wait_for_timeout(1500)
            await pg.screenshot(path=f"{OUT}/shot_{v.replace(':','_')}.png")
        print("\n".join(logs[-10:]))
        await b.close()

asyncio.run(main())
