"""Isolated input burst in a real Chrome page, not an FPS benchmark."""
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome")
    page=browser.new_page()
    page.goto((Path('.map-work')/'K5-K14-viewer.html').resolve().as_uri())
    page.locator('[data-map-action="in"]').click()
    canvas=page.locator('#rv-plan-canvas')
    canvas.evaluate("""el=>el.addEventListener('pointerdown',e=>el.dataset.pid=e.pointerId,{once:true})""")
    page.mouse.move(520,300)
    page.mouse.down()
    count=canvas.evaluate("""async el=>{
        const seen=[], before=el.getAttribute('viewBox');
        const observer=new MutationObserver(records=>seen.push(...records));
        observer.observe(el,{attributes:true,attributeFilter:['viewBox']});
        for(let i=1;i<=120;i++)el.dispatchEvent(new PointerEvent('pointermove',{
          pointerId:+el.dataset.pid, pointerType:'mouse',buttons:1,clientX:520+i,clientY:300
        }));
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
        observer.disconnect();
        return [seen.length,el.getAttribute('viewBox')!==before];
    }""")
    page.mouse.up()
    browser.close()
    print('120 synthetic moves in one burst. viewBox writes, moved:',count)
    assert count==[1,True]
