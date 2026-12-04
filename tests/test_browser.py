import os
import shutil
from pathlib import Path
import pytest
from semantic.service.vocabulary import ROOT
from .conftest import TEST_PASSWORD
from .test_api import running_app


@pytest.mark.integration
def test_browser_catalog_search_admin_editor_and_academic_module(running_app):
    playwright = pytest.importorskip("playwright.sync_api", reason="Instala requirements-dev.txt para la prueba visual.")
    executable = os.getenv("SONORA_BROWSER")
    if not executable:
        if os.name == "nt":
            options = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                       r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
            executable = next((p for p in options if Path(p).exists()), None)
        else:
            executable = shutil.which("chromium") or shutil.which("google-chrome")
    if not executable:
        pytest.skip("No hay Chrome/Chromium/Edge instalado para la prueba visual opcional.")
    client, _, _, _ = running_app
    base_url = str(client.base_url).rstrip('/') + '/'
    with playwright.sync_playwright() as engine:
        browser = engine.chromium.launch(executable_path=executable, headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base_url + "login.html")
        page.locator('#login-form [name="username"]').fill("admin")
        page.locator('#login-form [name="password"]').fill(TEST_PASSWORD)
        page.locator('#login-form button:not([type="button"])').click()
        page.wait_for_url(base_url, timeout=30000)
        playwright.expect(page.locator('#search-status')).to_contain_text('2 concierto', timeout=30000)
        page.locator('#semantic-search [name="nombre"]').fill("Aurora")
        page.get_by_role('button', name='Buscar conciertos').click()
        playwright.expect(page.locator('#search-status')).to_contain_text('1 concierto')
        playwright.expect(page.locator('.concert-card')).to_have_count(1)
        page.locator('#user-search').fill('otro')
        playwright.expect(page.locator('#users-table')).to_contain_text('otro')
        playwright.expect(page.locator('#users-table tbody tr')).to_have_count(1)
        page.get_by_role('button', name='Modificar evento').click()
        playwright.expect(page.locator('#event-modal')).to_be_visible()
        assert page.locator('.ticket-row').first.get_attribute('data-ticket-id') == 'demo'
        page.locator('#event-modal').get_by_role('button', name='Guardar cambios').click()
        playwright.expect(page.locator('#event-modal')).to_be_hidden(timeout=30000)
        page.screenshot(path=str(ROOT / '.private' / 'catalogo-desktop.png'), full_page=True)
        page.goto(base_url + 'semantica.html')
        playwright.expect(page.locator('#page-status')).to_contain_text('lista', timeout=30000)
        assert page.locator('#stats .stat').count() == 10
        page.locator('#question').select_option('pc13')
        page.locator('#question-form [name="inferred"]').select_option('false')
        page.get_by_role('button', name='Ejecutar pregunta').click()
        playwright.expect(page.locator('#question-status')).to_contain_text('0 resultado')
        page.locator('#question-form [name="inferred"]').select_option('true')
        page.get_by_role('button', name='Ejecutar pregunta').click()
        playwright.expect(page.locator('#question-status')).to_contain_text('2 resultado')
        page.get_by_role('button', name='Comparar grafos').click()
        playwright.expect(page.locator('#demo-status')).to_contain_text('2 nuevos')
        page.get_by_role('button', name='Ejecutar consulta').click()
        playwright.expect(page.locator('#console-status')).to_contain_text('2 resultado', timeout=15000)
        page.locator('#console-query').fill('INSERT DATA { <urn:a> <urn:b> <urn:c> }')
        page.get_by_role('button', name='Ejecutar consulta').click()
        playwright.expect(page.locator('#console-status')).to_have_class('error', timeout=15000)
        page.screenshot(path=str(ROOT / '.private' / 'semantica-desktop.png'), full_page=True)
        page.set_viewport_size({"width": 375, "height": 812})
        page.screenshot(path=str(ROOT / '.private' / 'semantica-mobile.png'), full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        assert errors == []
        browser.close()
