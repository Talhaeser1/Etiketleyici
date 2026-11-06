"""İzole veri kopyasında çalışan tarayıcı sunucusu."""

import contextlib
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

import pytest
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(os.environ.get("E2E_SOURCE", Path(os.environ["LOCALAPPDATA"]) / "Temp" / "abdul_test_veri"))
TARGET = Path(os.environ.get("E2E_DATA", Path(os.environ["LOCALAPPDATA"]) / "Temp" / "abdul_e2e" / "d1"))


def pytest_addoption(parser):
    parser.addoption("--e2e-port", type=int, default=5101, help="E2E sunucu portu")
    parser.addoption("--e2e-data", default=str(TARGET), help="E2E veri kopyası")


@pytest.fixture(scope="session")
def e2e_data(request):
    source = SOURCE.resolve()
    target = Path(request.config.getoption("--e2e-data")).resolve()
    forbidden = Path("C:/Users/Talha Eser/Downloads/testt3").resolve()
    assert source != forbidden and target != forbidden
    assert source.is_dir(), f"Test verisi yok: {source}"
    assert target != source and source not in target.parents
    target.mkdir(parents=True, exist_ok=True)
    if not any(target.iterdir()):
        shutil.copytree(source, target, dirs_exist_ok=True)
    assert any(target.glob("*.jpg")), f"Test kopyasında görüntü yok: {target}"
    return target


@contextlib.contextmanager
def _server(data, port, log_name):
    with socket.socket() as probe:
        assert probe.connect_ex(("127.0.0.1", port)) != 0, f"Port dolu: {port}"
    log = (data.parent / log_name).open("w", encoding="utf-8")
    process = subprocess.Popen(
        [sys.executable, "run.py", "--images", str(data), "--calisma",
         str(data / "e2e_calisma"), "--device", "cpu", "--port", str(port)],
        cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
    )
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(120):
            if process.poll() is not None:
                raise RuntimeError(f"Sunucu kapandı: {process.returncode}; günlük: {log.name}")
            try:
                with urlopen(url, timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.5)
        else:
            raise TimeoutError(f"Sunucu açılmadı: {log.name}")
        yield url
    finally:
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=8)
        log.close()


@pytest.fixture(scope="session")
def e2e_server(request, e2e_data):
    with _server(e2e_data, request.config.getoption("--e2e-port"), "d1-server.log") as url:
        yield url


@pytest.fixture(scope="session")
def e2e_server_d2(e2e_data_d2):
    with _server(e2e_data_d2, 5102, "d2-server.log") as url:
        yield url


@pytest.fixture(scope="session")
def e2e_server_d3(e2e_data_d3):
    with _server(e2e_data_d3, 5103, "d3-server.log") as url:
        yield url


@pytest.fixture(scope="session")
def e2e_context():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=False,
                                      permissions=["clipboard-read", "clipboard-write"])
        try:
            yield context
        finally:
            context.close()
            browser.close()
