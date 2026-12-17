"""Read-only mobile browser smoke test; serve project on port 8765 first."""
from playwright.sync_api import sync_playwright
import os
base='http://127.0.0.1:8765/'
def check_width(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'horizontal overflow'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,args=['--no-sandbox'])
    for width in (320,390,430):
        page=browser.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True)
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(base+'v20_mobile168.html')
        page.get_by_text('ORTAK MAÇ ANALİZİ',exact=True).click()
        page.locator('.matchcard').first.wait_for(timeout=20000)
        page.locator('#search').fill('Arsenal')
        page.locator('.matchcard').first.wait_for()
        check_width(page)
        page.locator('.matchcard').first.click()
        page.locator('.motorcard').first.wait_for()
        check_width(page)
        if page.locator('summary').count():
            page.locator('summary').first.click()
            check_width(page)
        page.locator('#all').click()
        page.locator('#phase').select_option('live')
        assert 'Eşleşen maç kaydı yok' in page.locator('#matches').inner_text()
        assert not errors,errors
        page.close()
    page=browser.new_page(viewport={'width':390,'height':844})
    page.goto(base+'v20_motor_mobile169.html?motor=PUSULA%20X')
    page.get_by_text('Tüm motorları gör →',exact=True).first.click(timeout=20000)
    page.locator('.motorcard').first.wait_for(timeout=20000)
    assert 'PUSULA X' in page.locator('#motors').inner_text()
    check_width(page)
    page.goto(base+'v20_lab177.html?lab=olympus')
    page.get_by_role('button',name='Kalıcı arşiv',exact=True).click(timeout=20000)
    page.get_by_text('Tüm motorları gör →',exact=True).first.click(timeout=20000)
    page.locator('.motorcard').first.wait_for(timeout=20000)
    assert 'Olympus Lab' in page.locator('#motors').inner_text()
    check_width(page)
    page.goto(base+'v20_live180.html')
    page.get_by_text('Canlı kaynak henüz bağlı değil.',exact=True).wait_for()
    assert 'Gösterilecek doğrulanmış canlı tahmin yok.' in page.locator('#matches').inner_text()
    browser.close()
print('Mobile browser smoke test passed: 320, 390, 430px; motor and Olympus links; inactive live state.')
