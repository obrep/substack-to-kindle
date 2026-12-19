import time
import urllib.request
from datetime import datetime

from bs4 import BeautifulSoup

import processor as p


def parsed(subject, mid="<a@b>"):
    return p.ParsedEmail(subject=subject, author="A", html_content="<p>x</p>",
                         date=datetime(2026, 1, 1), message_id=mid)


def test_filename_unique_and_never_empty():
    a = p.make_filename(parsed("Same long title " * 10, "<1@x>"))
    b = p.make_filename(parsed("Same long title " * 10, "<2@x>"))
    assert a != b and len(a) <= 69
    assert p.make_filename(parsed("🎉🎉 !!!")).startswith("Newsletter - ")


def test_shrink_substack_image_url():
    u = "https://substackcdn.com/image/fetch/$s_!x!,w_1456,c_limit,f_auto/https%3A%2F%2Fa.png"
    assert ",w_800," in p.shrink_substack_image_url(u)
    small = u.replace("w_1456", "w_300")
    assert p.shrink_substack_image_url(small) == small
    assert p.shrink_substack_image_url("https://example.com/w_2000,/a.png").endswith("w_2000,/a.png")


def test_tracking_pixels():
    soup = BeautifulSoup('<img width="1" height="1" src="x"><img style="height: 1px" src="y">'
                         '<img src="z" width="600">', "html.parser")
    assert [p.is_tracking_pixel(i) for i in soup.find_all("img")] == [True, True, False]


def test_cleaner_drops_presentation():
    html = ('<div class="body markup"><p style="color:#363737;text-align:left;font-family:SF Pro">Hi</p>'
            '<table><tr><td></td><td><img src="https://substackcdn.com/i.png"></td><td></td></tr></table>'
            '<table><tr><td>a</td><td>b</td></tr></table></div>')
    out = p.clean_substack_html(html)
    body = out.split("<body>")[1]
    assert "style=" not in body and "class=" not in body
    assert body.count("<table") == 1  # real 2-column data table kept, image table unwrapped


def test_state_dedupe_and_retry(tmp_path):
    s = p.State(tmp_path / ".state.json")
    assert not s.exists
    s.put("<1>", status="done", subject_key=p.subject_key("The Pulse"), epub="a.epub",
          kindle_sent=False, kindle_attempts=1)
    assert s.is_duplicate("<2>", p.subject_key("Fw: The Pulse"))
    assert not s.is_duplicate("<1>", p.subject_key("The Pulse"))
    assert [m for m, _ in s.pending_kindle(3)] == ["<1>"]
    s2 = p.State(tmp_path / ".state.json")
    assert s2.exists and s2.get("<1>")["epub"] == "a.epub"


def test_feed_server_head_and_hidden_files(tmp_path):
    (tmp_path / "x.epub").write_bytes(b"PK\x03\x04data")
    (tmp_path / ".state.json").write_text("{}")
    p.write_opds_feed(tmp_path, "N", 30)
    srv = p.start_feed_server(tmp_path, 0, health=lambda: (False, "stale"))
    port = srv.server_address[1]
    base = f"http://127.0.0.1:{port}"
    try:
        r = urllib.request.urlopen(urllib.request.Request(base + "/x.epub", method="HEAD"))
        assert r.status == 200 and r.read() == b"" and r.headers["Content-Length"] == "8"
        assert b'href="/x.epub"' in urllib.request.urlopen(base + "/opds").read()
        for path in ("/.state.json", "/", "/..%2fetc"):
            try:
                urllib.request.urlopen(base + (path if path != "/" else "/sub/"))
                raise AssertionError(path)
            except urllib.error.HTTPError as e:
                assert e.code == 404
        try:
            urllib.request.urlopen(base + "/health")
            raise AssertionError("health should be 503")
        except urllib.error.HTTPError as e:
            assert e.code == 503
    finally:
        srv.shutdown()
