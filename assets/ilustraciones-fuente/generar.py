"""Ilustraciones originales de Ichi Coffee (SVG → WebP).
Estilo: plano con degradados suaves, paleta de la marca, sello hanko 一 en las piezas de la marca."""
import os

OUT = os.path.join(os.path.dirname(__file__), 'svg')
os.makedirs(OUT, exist_ok=True)

SUMI, WASHI, KRAFT, MATCHA, SHU = '#1C1C1E', '#F7F5F0', '#D4B895', '#6B8E55', '#D9381E'

DEFS_COMUNES = f'''
<linearGradient id="vapor" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#D4B895"/><stop offset="1" stop-color="#D4B895" stop-opacity="0"/></linearGradient>
<filter id="sombra" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>
<linearGradient id="ceramica" x1="0" x2="1"><stop offset="0" stop-color="#DCD4C6"/><stop offset=".3" stop-color="#FFFFFF"/><stop offset=".62" stop-color="#F4EFE7"/><stop offset="1" stop-color="#CFC6B6"/></linearGradient>
<linearGradient id="plato" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E4DDD0"/></linearGradient>
<linearGradient id="vidrio" x1="0" x2="1"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".55"/><stop offset=".18" stop-color="#FFFFFF" stop-opacity=".1"/><stop offset=".8" stop-color="#FFFFFF" stop-opacity=".05"/><stop offset="1" stop-color="#FFFFFF" stop-opacity=".4"/></linearGradient>
'''


def svg(cuerpo, defs='', w=800, h=800):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs>{DEFS_COMUNES}{defs}</defs>{cuerpo}</svg>'


def sombra(cx=400, cy=690, rx=250, ry=34, op=.18):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{SUMI}" opacity="{op}" filter="url(#sombra)"/>'


def hanko(x, y, s=1.0, rot=-6):
    """Sello rojo con el trazo de 一"""
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({s})">'
            f'<rect x="-22" y="-22" width="44" height="44" rx="8" fill="{SHU}"/>'
            f'<rect x="-18" y="-18" width="36" height="36" rx="6" fill="none" stroke="{WASHI}" stroke-opacity=".5" stroke-width="1.2"/>'
            f'<path d="M-13 1.5c5-2.2 14-3.3 22-2.4 1.6.2 2.5 1 1.8 1.9-.6.7-1.6.8-2.7.7-7-.4-13.6.1-19.7 1.4-1.8.3-2.7-.7-1.4-1.6Z" fill="{WASHI}"/>'
            f'<circle cx="9.6" cy="-.2" r="2.2" fill="{WASHI}"/></g>')


def vapor(x, y, n=3, alto=120, op=.55):
    s = ''
    for i in range(n):
        dx = (i - (n - 1) / 2) * 34
        alt = alto - (i % 2) * 22
        s += (f'<path d="M{x+dx} {y} c-20 -20 16 -40 -2 -62 c-16 -20 14 -34 4 -{alt-62}" fill="none" stroke="url(#vapor)" '
              f'stroke-width="8" stroke-linecap="round" opacity="{op - i*0.06:.2f}"/>')
    return s


def taza(w=170, h=170, rimY=380, liquido=('#C9894F', '#6A3818'), arte='', asa=True, saucer=True, marca=True, plato_ry=62):
    """Taza de cerámica vista un poco desde arriba, con plato."""
    x0, x1, yb = 400 - w, 400 + w, rimY + h
    s = ''
    if saucer:
        s += sombra(400, yb + 46, w + 110, 40, .2)
        s += f'<ellipse cx="400" cy="{yb+16}" rx="{w+100}" ry="{plato_ry}" fill="url(#plato)"/>'
        s += f'<ellipse cx="400" cy="{yb+10}" rx="{w+62}" ry="{plato_ry-20}" fill="#EAE3D7"/>'
        s += f'<ellipse cx="400" cy="{yb+4}" rx="{w*0.62}" ry="{plato_ry*0.42}" fill="#D8D0C2"/>'
    else:
        s += sombra(400, yb + 18, w + 40, 30)
    if asa:
        s += (f'<path d="M{x1-14} {rimY+h*0.18} C{x1+92} {rimY+h*0.08} {x1+96} {rimY+h*0.7} {x1-34} {rimY+h*0.78}" '
              f'fill="none" stroke="#E7E0D3" stroke-width="30" stroke-linecap="round"/>')
        s += (f'<path d="M{x1-14} {rimY+h*0.18} C{x1+92} {rimY+h*0.08} {x1+96} {rimY+h*0.7} {x1-34} {rimY+h*0.78}" '
              f'fill="none" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round" opacity=".7"/>')
    s += (f'<path d="M{x0} {rimY} C{x0} {rimY+h*0.82} {400-w*0.55} {yb} 400 {yb} '
          f'C{400+w*0.55} {yb} {x1} {rimY+h*0.82} {x1} {rimY} Z" fill="url(#ceramica)"/>')
    ry = w * 0.28
    s += f'<ellipse cx="400" cy="{rimY}" rx="{w}" ry="{ry}" fill="#FBF8F3"/>'
    s += f'<ellipse cx="400" cy="{rimY+3}" rx="{w*0.9}" ry="{ry*0.86}" fill="url(#liq)"/>'
    s += f'<g transform="translate(400 {rimY+3}) scale(1 {ry*0.86/(w*0.9):.3f})">{arte}</g>'
    if marca:
        s += hanko(400 - w * 0.42, rimY + h * 0.45, 0.9 * w / 170)
    defs = (f'<radialGradient id="liq" cx=".5" cy=".45" r=".6"><stop offset="0" stop-color="{liquido[0]}"/>'
            f'<stop offset="1" stop-color="{liquido[1]}"/></radialGradient>')
    return s, defs


def arte_rosetta(r):
    """Latte art en forma de rosetta (coordenadas de un círculo de radio r)"""
    c = '#F8EEDF'
    hojas = ''
    for i in range(6):
        y = -r * 0.62 + i * r * 0.2
        ancho = r * (0.32 + i * 0.07)
        hojas += f'<path d="M{-ancho} {y} Q0 {y - r*0.2} {ancho} {y} Q0 {y + r*0.07} {-ancho} {y}Z" fill="{c}"/>'
    return (hojas + f'<path d="M0 {-r*0.78} L0 {r*0.62}" stroke="{c}" stroke-width="{r*0.05}" stroke-linecap="round"/>'
            f'<path d="M{-r*0.2} {r*0.45} Q0 {r*0.78} {r*0.2} {r*0.45} Q0 {r*0.55} {-r*0.2} {r*0.45}Z" fill="{c}"/>')


def arte_corazon(r, cacao=False):
    c = '#F8EEDF'
    s = (f'<path d="M0 {r*0.5} C{-r*0.75} {r*0.05} {-r*0.6} {-r*0.62} 0 {-r*0.3} '
         f'C{r*0.6} {-r*0.62} {r*0.75} {r*0.05} 0 {r*0.5}Z" fill="{c}"/>'
         f'<circle cx="0" cy="0" r="{r*0.98}" fill="none" stroke="{c}" stroke-width="{r*0.06}" opacity=".5"/>')
    if cacao:
        import random
        rnd = random.Random(7)
        for _ in range(70):
            a, d = rnd.random() * 6.283, r * 0.95 * rnd.random() ** .5
            from math import cos, sin
            s += f'<circle cx="{d*cos(a):.1f}" cy="{d*sin(a):.1f}" r="{rnd.uniform(1.5,3.2):.1f}" fill="#6A3818" opacity=".55"/>'
    return s


def arte_crema(r):
    """Crema de espresso con vetas"""
    s = f'<circle r="{r}" fill="#B9773E" opacity=".5"/>'
    for i, (a, b) in enumerate([(-.5, .2), (-.1, .45), (.3, -.1), (-.35, -.45)]):
        s += f'<path d="M{a*r} {b*r} q{r*0.25} {-r*0.12} {r*0.5} 0" stroke="#E0A86A" stroke-width="{r*0.07}" fill="none" stroke-linecap="round" opacity=".8"/>'
    return s


def escribir(nombre, cuerpo, defs='', w=800, h=800):
    with open(os.path.join(OUT, nombre + '.svg'), 'w') as f:
        f.write(svg(cuerpo, defs, w, h))


# ---------------- Productos ----------------
# Espresso: taza chica, crema con vetas y dos granos en el plato
s, d = taza(w=118, h=118, rimY=440, liquido=('#A8662F', '#3E1F0C'), arte=arte_crema(106), plato_ry=50)
granos = ''.join(f'<g transform="translate({x} {y}) rotate({r})"><ellipse rx="17" ry="12" fill="#4A2612"/><path d="M-13 0 q13 -5 26 0" stroke="#2B150A" stroke-width="3" fill="none"/></g>'
                 for x, y, r in [(222, 610, -20), (250, 628, 15)])
escribir('espresso', s + granos + vapor(400, 400, 2, 110), d)

# Americano: taza alta tipo mug, café oscuro
s, d = taza(w=140, h=230, rimY=300, liquido=('#5A2E14', '#2B150A'), arte='<circle r="120" fill="#7A4421" opacity=".35"/>', saucer=False)
escribir('americano', vapor(400, 270, 3, 130) + s, d)

# Latte: taza ancha con rosetta
s, d = taza(w=185, h=165, rimY=370, liquido=('#D49A62', '#8A4E25'), arte=arte_rosetta(166))
escribir('latte', vapor(400, 330, 3, 120, .4) + s, d)

# Capuchino: corazón con cacao espolvoreado
s, d = taza(w=170, h=170, rimY=370, liquido=('#E8C9A2', '#9C6234'), arte=arte_corazon(150, cacao=True))
escribir('capuchino', vapor(400, 330, 2, 110, .4) + s, d)

# Chai: taza con canela y anís estrella
s, d = taza(w=165, h=165, rimY=380, liquido=('#D8A974', '#9A6232'),
            arte='<circle r="140" fill="#F3E2C8" opacity=".55"/><circle r="70" fill="#F3E2C8" opacity=".5"/>')
canela = ''.join(f'<g transform="translate({x} {y}) rotate({r})"><rect x="-70" y="-11" width="140" height="22" rx="11" fill="#9A5A2C"/><rect x="-70" y="-11" width="140" height="8" rx="4" fill="#B87440"/><ellipse cx="70" cy="0" rx="6" ry="11" fill="#6E3D1B"/></g>'
                 for x, y, r in [(230, 640, -8), (250, 662, 4)])
anis = '<g transform="translate(590 650)">' + ''.join(f'<path d="M0 0 L{0} -34 Q8 -20 0 0" fill="#5A3317" transform="rotate({a})"/><ellipse cx="0" cy="-22" rx="7" ry="13" fill="#7A4521" transform="rotate({a})"/>' for a in range(0, 360, 45)) + '<circle r="7" fill="#3E220F"/></g>'
escribir('chai', vapor(400, 340, 3, 110, .4) + s + canela + anis, d)

# Matcha latte: chawan oscuro con espuma verde y chasen (batidor de bambú)
matcha_defs = '''<radialGradient id="espuma" cx=".45" cy=".4" r=".7"><stop offset="0" stop-color="#B8D08A"/><stop offset=".7" stop-color="#7FA35A"/><stop offset="1" stop-color="#5E8A3E"/></radialGradient>
<linearGradient id="chawan" x1="0" x2="1"><stop offset="0" stop-color="#2A2A2D"/><stop offset=".35" stop-color="#55555A"/><stop offset=".6" stop-color="#3B3B3F"/><stop offset="1" stop-color="#1C1C1E"/></linearGradient>
<linearGradient id="bambu" x1="0" x2="1"><stop offset="0" stop-color="#C9A66B"/><stop offset=".5" stop-color="#E9D3A4"/><stop offset="1" stop-color="#B08A50"/></linearGradient>'''
bowl = (sombra(360, 640, 250, 34, .22)
        + '<path d="M120 420 C120 560 220 630 360 630 C500 630 600 560 600 420 Z" fill="url(#chawan)"/>'
        + '<path d="M150 470 C200 520 240 500 280 540 C320 500 380 545 420 505 C470 540 520 500 570 470" fill="none" stroke="#C19E72" stroke-width="10" opacity=".55" stroke-linecap="round"/>'
        + '<rect x="290" y="626" width="140" height="22" rx="6" fill="#2A2A2D"/>'
        + '<ellipse cx="360" cy="420" rx="240" ry="62" fill="#3B3B3F"/>'
        + '<ellipse cx="360" cy="424" rx="218" ry="52" fill="url(#espuma)"/>')
import random
rnd = random.Random(3)
for _ in range(60):
    from math import cos, sin
    a, dd = rnd.random() * 6.283, rnd.random() ** .5
    bowl += f'<circle cx="{360 + 200*dd*cos(a):.0f}" cy="{424 + 46*dd*sin(a):.0f}" r="{rnd.uniform(2,5):.1f}" fill="#E4EDCF" opacity=".7"/>'
bowl += hanko(250, 545, 0.95)
chasen = '<g transform="translate(640 560) rotate(14)">'
chasen += '<rect x="-24" y="-250" width="48" height="160" rx="22" fill="url(#bambu)"/><rect x="-24" y="-180" width="48" height="10" fill="#A67F45"/>'
for i in range(-9, 10):
    chasen += f'<path d="M{i*2.5} -95 C{i*4} -40 {i*7} -10 {i*6.5} 40" stroke="#D8BC86" stroke-width="3.4" fill="none"/>'
chasen += '<ellipse cx="0" cy="40" rx="62" ry="12" fill="#C9A66B" opacity=".5"/></g>'
escribir('matcha', chasen + bowl, matcha_defs)


def vaso_alto(capas, crema_color='#FFFFFF', extra='', popote='shu'):
    """Vaso de malteada con capas (clip), crema batida, cereza y popote"""
    d = '<clipPath id="vaso"><path d="M265 250 L535 250 L500 640 Q400 668 300 640 Z"/></clipPath>'
    s = sombra(400, 668, 170, 26, .2)
    if popote:
        s += f'<g transform="rotate(14 470 200)"><rect x="452" y="40" width="34" height="400" rx="16" fill="{SHU}"/>'
        s += ''.join(f'<rect x="452" y="{60+i*46}" width="34" height="18" fill="{WASHI}" opacity=".9"/>' for i in range(8)) + '</g>'
    s += '<g clip-path="url(#vaso)">'
    for y, alto, color in capas:
        s += f'<rect x="240" y="{y}" width="320" height="{alto}" fill="{color}"/>'
    s += extra + '</g>'
    s += '<path d="M265 250 L535 250 L500 640 Q400 668 300 640 Z" fill="url(#vidrio)" stroke="#FFFFFF" stroke-opacity=".8" stroke-width="5"/>'
    s += '<path d="M292 280 L322 610" stroke="#FFFFFF" stroke-width="14" stroke-linecap="round" opacity=".45"/>'
    # crema batida en espiral
    s += f'<ellipse cx="400" cy="252" rx="140" ry="30" fill="{crema_color}"/>'
    for i, (rx, y) in enumerate([(130, 230), (108, 200), (82, 172), (52, 146)]):
        s += f'<ellipse cx="{400 + (i%2)*10 - 5}" cy="{y}" rx="{rx}" ry="34" fill="{crema_color}"/>'
        s += f'<path d="M{400-rx+14} {y+8} Q400 {y+30} {400+rx-14} {y+8}" stroke="#E6DED1" stroke-width="6" fill="none" opacity=".8"/>'
    s += '<path d="M392 118 q4 -22 10 -30" stroke="#E6DED1" stroke-width="10" stroke-linecap="round" fill="none"/>'
    s += hanko(400, 470, 1.05, -4)
    return s, d


# Malteada de vainilla: capas crema, cereza
s, d = vaso_alto([(250, 420, '#F4E6C6'), (250, 90, '#FAF1DD'), (520, 150, '#EFD9AA')])
s += f'<path d="M408 70 q20 -40 46 -52" stroke="#4F6B3B" stroke-width="6" fill="none" stroke-linecap="round"/><circle cx="406" cy="92" r="30" fill="{SHU}"/><circle cx="396" cy="82" r="8" fill="#FFFFFF" opacity=".55"/>'
escribir('malteada-vainilla', s, d)

# Malteada de espresso: capas café, granos encima
s, d = vaso_alto([(250, 420, '#B98A5E'), (250, 100, '#D7B48A'), (540, 130, '#7A4A28')],
                 extra='<path d="M240 330 Q330 300 400 330 T560 320" stroke="#6A3818" stroke-width="18" fill="none" opacity=".5"/>')
s += ''.join(f'<g transform="translate({x} {y}) rotate({r})"><ellipse rx="15" ry="11" fill="#4A2612"/><path d="M-11 0 q11 -4 22 0" stroke="#2B150A" stroke-width="3" fill="none"/></g>'
             for x, y, r in [(380, 132, -25), (420, 120, 20), (402, 104, 0)])
escribir('malteada-espresso', s, d)


def rebanada(cuerpo, cubierta, base=None, top_extra='', frente_extra=''):
    """Rebanada triangular de pastel sobre plato: cara superior, frente y lado"""
    s = sombra(400, 640, 260, 30, .2)
    s += '<ellipse cx="400" cy="610" rx="290" ry="66" fill="url(#plato)"/><ellipse cx="400" cy="604" rx="232" ry="46" fill="#EAE3D7"/>'
    # lado (derecho) y frente
    s += f'<path d="M560 330 L560 560 L440 610 L440 380 Z" fill="{cuerpo[1]}"/>'
    s += f'<path d="M180 330 L440 380 L440 610 L180 560 Z" fill="{cuerpo[0]}"/>'
    s += frente_extra
    if base:
        s += f'<path d="M180 530 L440 580 L440 610 L180 560 Z" fill="{base[0]}"/><path d="M440 580 L560 530 L560 560 L440 610 Z" fill="{base[1]}"/>'
    # cubierta superior
    s += f'<path d="M180 330 L560 330 L440 380 Z" fill="{cubierta}"/>'
    s += f'<path d="M180 330 L440 380 L440 392 Q310 372 180 344 Z" fill="{cubierta}" opacity=".9"/>'
    s += top_extra
    return s


# Pastel de zanahoria: capas con betún, nuez y zanahoria decorativa
capas = ''
for i, y in enumerate([395, 470, 545]):
    capas += f'<path d="M180 {y-55+5*i} L440 {y-5+5*i} L440 {y+12+5*i} L180 {y-38+5*i} Z" fill="#FBF3E4"/>'
puntos = ''.join(f'<circle cx="{200+ (i*53)%230}" cy="{380+ (i*37)%170}" r="4" fill="#E07A2E" opacity=".8"/>' for i in range(26))
s = rebanada(('#C68B4E', '#A8703A'), '#FBF3E4', frente_extra=capas + puntos,
             top_extra=('<g transform="translate(330 330)"><ellipse rx="34" ry="18" fill="#8A5A2B"/><path d="M-22 -4 q10 -12 22 0 q10 -12 22 0" stroke="#6B4320" stroke-width="4" fill="none"/></g>'
                        f'<g transform="translate(460 318) rotate(-20)"><path d="M0 -10 L60 0 L0 10 Z" fill="#E07A2E"/><path d="M0 -4 l-22 -14 M0 0 l-24 0 M0 4 l-22 14" stroke="{MATCHA}" stroke-width="5" stroke-linecap="round"/></g>'))
escribir('pastel-zanahoria', s)

# Cheesecake: base de galleta, cuerpo cremoso, frutos rojos
s = rebanada(('#F6E7C8', '#E9D3A8'), '#B92E18', base=('#C49A62', '#A87F4A'),
             top_extra=''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x, y, r, c in
                               [(300, 322, 20, '#D9381E'), (350, 330, 16, '#3B3B6B'), (400, 324, 20, '#D9381E'), (250, 330, 14, '#3B3B6B'), (460, 334, 15, '#3B3B6B')])
             + '<path d="M180 330 Q200 360 210 340 Q230 380 250 345 Q280 390 300 352 Q330 384 350 360 L440 380 L180 330Z" fill="#B92E18"/>')
escribir('cheesecake', s)

# Termo de acero sumi con sello
termo_defs = f'''<linearGradient id="acero" x1="0" x2="1"><stop offset="0" stop-color="#1C1C1E"/><stop offset=".28" stop-color="#55555A"/><stop offset=".45" stop-color="#2A2A2D"/><stop offset="1" stop-color="#111113"/></linearGradient>
<linearGradient id="tapa" x1="0" x2="1"><stop offset="0" stop-color="#9A9892"/><stop offset=".3" stop-color="#E9E7E3"/><stop offset="1" stop-color="#737278"/></linearGradient>'''
s = sombra(400, 690, 150, 26, .25)
s += '<rect x="300" y="190" width="200" height="490" rx="34" fill="url(#acero)"/>'
s += '<rect x="300" y="190" width="200" height="40" rx="14" fill="#3B3B3F"/>'
s += '<rect x="292" y="110" width="216" height="96" rx="26" fill="url(#tapa)"/><rect x="330" y="96" width="140" height="24" rx="10" fill="#BFBCB4"/>'
s += '<rect x="318" y="236" width="10" height="420" rx="5" fill="#FFFFFF" opacity=".18"/>'
s += hanko(400, 380, 1.4, -4)
s += f'<text x="400" y="470" text-anchor="middle" font-family="serif" font-size="30" letter-spacing="8" fill="{KRAFT}">ICHI</text>'
s += f'<text x="400" y="520" text-anchor="middle" font-family="serif" font-size="18" letter-spacing="6" fill="{KRAFT}" opacity=".8">COFFEE</text>'
escribir('termo', s, termo_defs)

# Vaso térmico reutilizable: cuerpo washi, tapa sumi, faja bermellón
s = sombra(400, 680, 170, 28, .22)
s += '<path d="M280 230 L520 230 L488 660 Q400 676 312 660 Z" fill="url(#ceramica)"/>'
s += f'<path d="M290 380 L510 380 L500 520 L300 520 Z" fill="{SHU}"/>'
s += ''.join(f'<path d="M{300+i*24} 386 L{304+i*23} 514" stroke="#B92E18" stroke-width="5" opacity=".6"/>' for i in range(9))
s += f'<rect x="262" y="176" width="276" height="64" rx="20" fill="{SUMI}"/><rect x="300" y="150" width="200" height="36" rx="14" fill="#2A2A2D"/><rect x="430" y="156" width="46" height="14" rx="7" fill="#55555A"/>'
s += f'<rect x="372" y="430" width="56" height="44" rx="8" fill="none" stroke="{WASHI}" stroke-width="3" opacity=".9"/>'
s += f'<path d="M382 455c6-3 18-4 30-3" stroke="{WASHI}" stroke-width="6" stroke-linecap="round"/>'
s += '<path d="M300 260 L326 640" stroke="#FFFFFF" stroke-width="12" stroke-linecap="round" opacity=".55"/>'
escribir('vaso-termico', s)

# ---------------- Marca ----------------
# Portada: noren con 一, farol con 珈琲 (kōhī = café), barra de madera, taza y dripper
hero_defs = '''<linearGradient id="madera" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#A78155"/><stop offset="1" stop-color="#866545"/></linearGradient>
<radialGradient id="farol" cx=".45" cy=".4" r=".7"><stop offset="0" stop-color="#F0705A"/><stop offset="1" stop-color="#B92E18"/></radialGradient>
<linearGradient id="noren" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1C1C1E"/><stop offset="1" stop-color="#2A2A2D"/></linearGradient>'''
h = f'<circle cx="600" cy="420" r="330" fill="{KRAFT}" opacity=".35"/>'
# noren
h += '<rect x="230" y="70" width="740" height="18" rx="9" fill="#866545"/>'
for i in range(3):
    x = 250 + i * 236
    h += f'<path d="M{x} 86 L{x+226} 86 L{x+226} 360 Q{x+113} 372 {x} 360 Z" fill="url(#noren)"/>'
h += (f'<g transform="translate(596 222) scale(7.2)"><path d="M-13 1.5c5-2.2 14-3.3 22-2.4 1.6.2 2.5 1 1.8 1.9-.6.7-1.6.8-2.7.7-7-.4-13.6.1-19.7 1.4-1.8.3-2.7-.7-1.4-1.6Z" fill="{WASHI}"/>'
      f'<circle cx="9.6" cy="-.2" r="2.2" fill="{WASHI}"/></g>')
h += f'<text x="368" y="330" text-anchor="middle" font-family="serif" font-size="30" letter-spacing="10" fill="{KRAFT}">ICHI</text>'
h += f'<text x="836" y="330" text-anchor="middle" font-family="serif" font-size="30" letter-spacing="8" fill="{KRAFT}">COFFEE</text>'
# farol
h += '<line x1="1050" y1="40" x2="1050" y2="140" stroke="#3B3B3F" stroke-width="5"/>'
h += '<rect x="1018" y="136" width="64" height="16" rx="5" fill="#1C1C1E"/><rect x="1018" y="388" width="64" height="16" rx="5" fill="#1C1C1E"/>'
h += '<ellipse cx="1050" cy="270" rx="92" ry="128" fill="url(#farol)"/>'
h += '<clipPath id="farolclip"><ellipse cx="1050" cy="270" rx="92" ry="128"/></clipPath><g clip-path="url(#farolclip)">' + ''.join(f'<path d="M{950} {160+i*24} Q1050 {150+i*24} {1150} {160+i*24}" stroke="#962614" stroke-width="2" fill="none" opacity=".5"/>' for i in range(11)) + '</g>'
h += f'<text x="1050" y="250" text-anchor="middle" font-family="Shippori Mincho, serif" font-weight="800" font-size="62" fill="{WASHI}">珈</text>'
h += f'<text x="1050" y="322" text-anchor="middle" font-family="Shippori Mincho, serif" font-weight="800" font-size="62" fill="{WASHI}">琲</text>'
h += '<line x1="1050" y1="404" x2="1050" y2="440" stroke="#1C1C1E" stroke-width="4"/>'
# barra
h += '<rect x="60" y="640" width="1080" height="40" rx="8" fill="url(#madera)"/><rect x="80" y="680" width="1040" height="120" fill="#634B35"/>'
h += ''.join(f'<line x1="{80+i*130}" y1="690" x2="{80+i*130}" y2="800" stroke="#4F3B29" stroke-width="3"/>' for i in range(9))
# taza (reusa la de latte, escalada)
t, td = taza(w=150, h=135, rimY=470, liquido=('#D49A62', '#8A4E25'), arte=arte_rosetta(135), plato_ry=52)
h += f'<g transform="translate(-40 22)">{vapor(400, 440, 3, 80, .6)}{t}</g>'
# dripper V60 con servidor de vidrio
h += '<g transform="translate(820 400)">'
h += '<path d="M-70 160 L70 160 L60 236 Q0 250 -60 236 Z" fill="#FFFFFF" fill-opacity=".35" stroke="#FFFFFF" stroke-width="4"/><path d="M-62 196 L62 196 L58 234 Q0 246 -58 234 Z" fill="#6A3818"/>'
h += '<rect x="-86" y="146" width="172" height="16" rx="8" fill="#F4EFE7"/>'
h += '<path d="M-96 40 L96 40 L20 148 L-20 148 Z" fill="url(#ceramica)"/>'
h += ''.join(f'<path d="M{-80+i*20} 50 L{-14+i*3.6} 140" stroke="#D8D0C2" stroke-width="3"/>' for i in range(9))
h += '<ellipse cx="0" cy="40" rx="96" ry="16" fill="#FBF8F3"/><ellipse cx="0" cy="42" rx="80" ry="11" fill="#5A2E14"/>'
h += '</g>'
escribir('hero', h, hero_defs + f'<linearGradient id="liq"><stop stop-color="#C9894F"/></linearGradient>' + td, 1200, 840)

# Oficio: tetera de cuello de cisne vertiendo sobre el dripper (el "takumi" del barista)
o = f'<circle cx="420" cy="430" r="300" fill="{MATCHA}" opacity=".16"/>'
o += sombra(420, 720, 230, 28, .2)
# servidor
o += '<path d="M330 560 L510 560 L496 700 Q420 722 344 700 Z" fill="#FFFFFF" fill-opacity=".35" stroke="#FFFFFF" stroke-width="5"/>'
o += '<path d="M336 620 L504 620 L496 700 Q420 720 344 700 Z" fill="#6A3818"/><path d="M508 590 q50 10 40 60 q-6 20 -36 22" stroke="#FFFFFF" stroke-width="8" fill="none"/>'
# dripper
o += '<rect x="318" y="540" width="204" height="20" rx="10" fill="#F4EFE7"/>'
o += '<path d="M300 400 L540 400 L452 542 L388 542 Z" fill="url(#ceramica)"/>'
o += ''.join(f'<path d="M{318+i*22} 412 L{394+i*6.5} 532" stroke="#D8D0C2" stroke-width="3"/>' for i in range(10))
o += '<ellipse cx="420" cy="400" rx="120" ry="20" fill="#FBF8F3"/><ellipse cx="420" cy="403" rx="100" ry="14" fill="#7A4421"/>'
o += '<circle cx="420" cy="403" r="24" fill="#C9894F" opacity=".6" transform="scale(1 1)"/>'
# chorro
o += '<path d="M512 180 C470 230 432 300 422 398" stroke="#E6D3B8" stroke-width="6" fill="none" stroke-linecap="round" opacity=".9"/>'
# tetera
o += '<g transform="translate(610 170) rotate(-24)">'
o += f'<path d="M-90 -10 Q-96 110 0 118 Q96 110 90 -10 Z" fill="{SUMI}"/><rect x="-96" y="-28" width="192" height="26" rx="12" fill="#3B3B3F"/>'
o += '<rect x="-30" y="-58" width="60" height="34" rx="12" fill="#2A2A2D"/><circle cx="0" cy="-62" r="12" fill="#55555A"/>'
o += '<path d="M-80 70 C-180 70 -200 -20 -240 -60" stroke="#2A2A2D" stroke-width="16" fill="none" stroke-linecap="round"/>'
o += '<path d="M86 0 C170 10 170 100 80 100" stroke="#55555A" stroke-width="18" fill="none"/>'
o += '<path d="M-60 0 L-62 90" stroke="#FFFFFF" stroke-width="10" stroke-linecap="round" opacity=".18"/>'
o += '</g>'
o += hanko(250, 640, 1.2)
escribir('oficio', o, '', 840, 800)
print('ok', sorted(os.listdir(OUT)))
