"""HTTP tests for backend/main.py.

Run from the repository root: python backend/test_main.py
The tests start the real application on a free local port and call it over HTTP.
"""
import json
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent))
import main  # noqa: E402

ce = main.ce
NOMINAL_COCOMO1 = {name: "n" for name in ce.COCOMO1_EM}
NOMINAL_SCALE = {name: "n" for name in ce.SCALE_VALUES}
NOMINAL_POST = {name: "n" for name in ce.POST_EM}
BASE_URL = ""


def call(path, body=None, headers=None, method=None):
    """Send a request and return (status, headers, parsed JSON or text)."""
    data = body if isinstance(body, bytes) or body is None else json.dumps(body).encode()
    request = urllib.request.Request(BASE_URL + path, data=data, method=method or ("POST" if data else "GET"),
                                     headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(request) as response:
            status, reply_headers, raw = response.status, response.headers, response.read()
    except urllib.error.HTTPError as error:
        status, reply_headers, raw = error.code, error.headers, error.read()
    try:
        return status, reply_headers, json.loads(raw)
    except ValueError:
        return status, reply_headers, raw.decode()


def post_estimate(method, size, engine=None, **inputs):
    return call("/estimate", {"method": method, "size": size, "engine": engine, "inputs": inputs})


def test_health_and_metadata():
    assert call("/health")[2] == {"status": "ok"}
    status, _, info = call("/metadata")
    assert status == 200 and set(info["methods"]) == set(ce.METHODS)
    for name, (_, _, engines) in ce.METHODS.items():
        assert info["methods"][name]["engines"] == list(engines)
    assert info["ratings"]["post_architecture"] == {k: list(v) for k, v in ce.POST_EM.items()}
    assert info["hours_per_pm_default"] == 152 and info["ai_nasa_modes"] == ["embedded", "semidetached"]


def test_estimates_equal_the_engine():
    requests = [
        ("basic", 5.7222, None, {"mode": "organic", "rate": 800}),
        ("intermediate", 5.7222, "ai", {"mode": "organic", "drivers": NOMINAL_COCOMO1, "rate": 800}),
        ("cocomo2_post", 5.7222, None, {"scale_ratings": NOMINAL_SCALE, "drivers": NOMINAL_POST, "rate": 800}),
        ("ai_china", 190.74, None, {"rate": 800, "developers": 2}),
        ("cocomo2_post", 0, None, {"scale_ratings": NOMINAL_SCALE, "drivers": NOMINAL_POST,
                                   "adapted": {"adapted_kloc": 24, "at": 100}}),
    ]
    for method, size, engine, inputs in requests:
        status, _, result = post_estimate(method, size, engine, **inputs)
        assert status == 200, result
        assert result == ce.estimate(method, size, engine=engine, **inputs), method


def test_errors_are_readable_messages():
    status, _, body = post_estimate("ai_nasa", 5, mode="organic", eaf=1)
    assert status == 422 and "no organic projects" in body["detail"]
    bad_requests = [
        {"size": 5},
        {"method": "basic", "size": True, "inputs": {"mode": "organic"}},
        {"method": "basic", "size": "5.7", "inputs": {"mode": "organic"}},
        {"method": "basic", "size": 5, "inputs": [1]},
        {"method": "basic", "size": 5, "inputs": {"mode": "organic", "engine": "ai"}},
        {"method": "basic", "size": 1e300, "inputs": {"mode": "embedded"}},
        b"{not json",
    ]
    for body in bad_requests:
        status, _, reply = call("/estimate", body)
        assert status == 422 and isinstance(reply["detail"], str), (body, reply)


def test_compare_keeps_failed_items_in_place():
    items = [
        {"method": "basic", "size": 5.7222, "inputs": {"mode": "organic"}},
        {"method": "ai_nasa", "size": 5, "inputs": {"mode": "organic", "eaf": 1}},
        {"method": "ai_china", "size": 190.74},
    ]
    status, _, reply = call("/estimate/compare", {"estimates": items})
    results = reply["estimates"]
    assert status == 200 and len(results) == 3
    assert results[0]["effort_pm"] > 0 and "detail" in results[1] and results[2]["method"] == "ai_china"


def test_case_study_matches_documented_results():
    status, _, case = call("/case-study")
    documented = json.loads((main.PROJECT_ROOT / "docs" / "library_case_study.json").read_text(encoding="utf-8"))
    assert status == 200 and len(case["estimates"]) == 15 and case == documented


def test_frontend_and_cors():
    status, headers, page = call("/")
    assert status == 200 and "<title>" in page and headers["content-type"].startswith("text/html")
    assert call("/app.js")[0] == 200
    preflight = {"Origin": "http://127.0.0.1:5500", "Access-Control-Request-Method": "POST"}
    assert call("/estimate", headers=preflight, method="OPTIONS")[1]["access-control-allow-origin"] == preflight["Origin"]
    foreign = {"Origin": "http://example.com", "Access-Control-Request-Method": "POST"}
    assert call("/estimate", headers=foreign, method="OPTIONS")[0] == 400


def start_server():
    """Start the application on a free port in a background thread and return the server."""
    global BASE_URL
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    BASE_URL = f"http://127.0.0.1:{port}"
    return server


def run():
    server = start_server()
    failures = []
    try:
        for name, test in sorted(globals().items()):
            if name.startswith("test_") and callable(test):
                try:
                    test()
                except Exception as error:
                    failures.append(f"{name}: {type(error).__name__}: {error}")
    finally:
        server.should_exit = True
    return failures


if __name__ == "__main__":
    tests = sorted(name for name in globals() if name.startswith("test_"))
    problems = run()
    print("\n".join(problems) or f"{len(tests)} backend tests passed")
    sys.exit(1 if problems else 0)
