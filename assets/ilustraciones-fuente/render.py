import os, sys, glob
from playwright.sync_api import sync_playwright
from PIL import Image
SVG=os.path.join(os.path.dirname(os.path.abspath(__file__)),'svg'); PNG=os.path.join(os.path.dirname(os.path.abspath(__file__)),'png'); os.makedirs(PNG,exist_ok=True)
fuente=open('/home/claude/ichi-coffee/frontend/node_modules/@fontsource/shippori-mincho/files/shippori-mincho-japanese-800-normal.woff2','rb').read() if os.path.exists('/home/claude/ichi-coffee/frontend/node_modules/@fontsource/shippori-mincho/files/shippori-mincho-japanese-800-normal.woff2') else None
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome'); pg=b.new_page()
    for f in sorted(glob.glob(SVG+'/*.svg')):
        s=open(f).read(); n=os.path.basename(f)[:-4]
        import re; w,h=map(int,re.search(r'viewBox="0 0 (\d+) (\d+)"',s).groups())
        pg.set_viewport_size({'width':w,'height':h})
        css="<style>@font-face{font-family:'Shippori Mincho';src:url(file:///home/claude/ichi-coffee/frontend/node_modules/@fontsource/shippori-mincho/files/shippori-mincho-japanese-800-normal.woff2);font-weight:800}html,body{margin:0;background:transparent}</style>"
        pg.set_content(css+s); pg.wait_for_timeout(300)
        pg.locator('svg').screenshot(path=f'{PNG}/{n}.png', omit_background=True)
    b.close()
# hoja de contacto
ims=[Image.open(f).convert('RGBA') for f in sorted(glob.glob(PNG+'/*.png'))]
names=sorted(glob.glob(PNG+'/*.png'))
hoja=Image.new('RGB',(4*300,4*300),(247,245,240))
for i,im in enumerate(ims):
    im.thumbnail((290,290)); hoja.paste(im,((i%4)*300+5,(i//4)*300+5),im)
hoja.save('/tmp/shots/hoja.png'); print([os.path.basename(n) for n in names])
