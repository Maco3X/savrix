import functools, os, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
os.environ.setdefault("HOME", "/workspace")
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu")
os.environ.setdefault("FONTCONFIG_FILE", "/workspace/.chromelibs/fonts.conf")
from playwright.sync_api import sync_playwright

HERE = "/workspace/work/savrix-repo"
PORT = 8891
h = functools.partial(SimpleHTTPRequestHandler, directory=HERE)
h.log_message = lambda *a, **k: None
threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", PORT), h).serve_forever, daemon=True).start()
B = f"http://127.0.0.1:{PORT}"

with sync_playwright() as pw:
    br = pw.chromium.launch(args=["--no-sandbox"])
    p = br.new_page(viewport={"width": 390, "height": 844}, locale="uz-UZ")
    p.goto(B + "/market/index.html", wait_until="load")
    p.wait_for_timeout(1200)
    res = p.evaluate("""() => {
      const mk = (id, name, regions) => ({ id, name, price: 1000, available: true,
        store: { slug: 's'+id, name: 'S'+id, delivery_regions: regions } });
      S.all = [ mk(1, 'Buxoro tovari', ['Buxoro']), mk(2, 'Hamma joy', []), mk(3, 'Toshkent tovari', ['Toshkent shahri']) ];
      S.home = S.all.slice();
      const out = {};
      lsSet('savrix_market_delivery_region', '');
      out.all = deliverable(S.all).map(p => p.name);
      lsSet('savrix_market_delivery_region', 'Buxoro');
      out.buxoro = deliverable(S.all).map(p => p.name);
      lsSet('savrix_market_delivery_region', 'Andijon');
      out.andijon = deliverable(S.all).map(p => p.name);
      renderRegionBtn();
      out.label = document.getElementById('rgn-label').textContent;
      renderGrid();
      out.grid = Array.from(document.querySelectorAll('#grid .gname, #grid b')).map(e => e.textContent);
      out.empty = (document.querySelector('#grid .empty') || {}).textContent || '';
      lsSet('savrix_market_delivery_region', '');
      return out;
    }""")
    print("all:", res["all"])
    print("buxoro:", res["buxoro"])
    print("andijon:", res["andijon"])
    print("label:", res["label"])
    print("grid:", res["grid"])
    print("empty:", (res["empty"] or "")[:120])
    ok = (res["all"] == ["Buxoro tovari", "Hamma joy", "Toshkent tovari"]
          and res["buxoro"] == ["Buxoro tovari", "Hamma joy"]
          and res["andijon"] == ["Hamma joy"])
    print("FILTER OK" if ok else "FILTER FAIL")
    br.close()
