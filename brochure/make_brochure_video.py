#!/usr/bin/env python3
"""Long (5-10 min) 16:9 product-introduction video from the MAL brochure.

Usage: python3 brochure/make_brochure_video.py <pages_dir_200dpi> <out.mp4>
pages_dir holds p-01.png ... p-54.png (pdftoppm -r 200 -png brochure.pdf p).
"""
import json, os, subprocess, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PG, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1920, 1080, 25
XF = 0.5  # crossfade seconds
POP = os.path.join(ROOT, 'assets', 'Poppins-Bold.ttf')
FB = os.path.join(ROOT, 'assets', 'FreeSansBold.ttf')
LOGO = Image.open(os.path.join(ROOT, 'assets', 'logo.png')).convert('RGBA')
GREEN, DGREEN, YEL, RED, WHITE = (122, 184, 0), (20, 110, 40), (255, 205, 0), (210, 30, 30), (255, 255, 255)
CAT = {
    'ins': ('कीटनाशक', 'INSECTICIDES', (200, 40, 40)),
    'fun': ('फफूंदनाशक', 'FUNGICIDES', (30, 90, 180)),
    'pgr': ('पौध विकास नियामक, पोषक तत्व व जैविक उत्पाद', 'PGR • BIO STIMULANTS • NUTRIENTS', (30, 140, 50)),
    'her': ('खरपतवारनाशक', 'HERBICIDES', (220, 110, 0)),
}
_f = {}
def font(sz, p=POP):
    if (sz, p) not in _f:
        _f[(sz, p)] = ImageFont.truetype(p, sz, layout_engine=ImageFont.Layout.RAQM)
    return _f[(sz, p)]

def page(n):
    return Image.open(os.path.join(PG, f'p-{n:02d}.png')).convert('RGB')

def wrap(txt, f, maxw):
    words, lines, cur = txt.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if f.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def fit_font(txt, maxw, start, minsz=40, p=POP):
    sz = start
    while sz > minsz and font(sz, p).getlength(txt) > maxw:
        sz -= 4
    return font(sz, p)

def rounded(im, r):
    m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], r, fill=255)
    out = im.convert('RGBA'); out.putalpha(m); return out

def chip(d, xy, txt, f, bg, fg=WHITE, padx=28, pady=14, anchor_left=True):
    x, y = xy
    l, t, r, b = d.textbbox((0, 0), txt, font=f)
    w, h = r - l + 2 * padx, b - t + 2 * pady
    if not anchor_left: x -= w // 2
    d.rounded_rectangle([x, y, x + w, y + h], h // 2, fill=bg)
    d.text((x + padx - l, y + pady - t), txt, font=f, fill=fg)
    return w, h

def blurred_bg(img, dark=0.45):
    bg = img.copy(); bw, bh = bg.size
    s = max(W / bw, H / bh); bg = bg.resize((int(bw * s) + 1, int(bh * s) + 1))
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
    bg = bg.filter(ImageFilter.GaussianBlur(28))
    return Image.blend(bg, Image.new('RGB', (W, H), (0, 0, 0)), dark)

def footer(im):
    d = ImageDraw.Draw(im)
    d.rectangle([0, H - 70, W, H], fill=(255, 255, 255))
    d.rectangle([0, H - 76, W, H - 70], fill=GREEN)
    lg = LOGO.copy(); lg.thumbnail((200, 56)); im.paste(lg, (30, H - 64), lg)
    f = font(30)
    t = 'Modernagrigenetics.in   |   8349990003   |   0731-4647622'
    d.text((W - 40, H - 35), t, font=f, fill=(30, 30, 30), anchor='rm')

# ---------------------------------------------------------------- segments
# each segment: dict(base=RGB W×H static layer, vis=RGBA visual or None, box=(x,y,w,h) for the visual, dur, zoom)
SEG = []

def add(base, dur, vis=None, box=None, zoom=(1.0, 1.06), pan=(0, 0)):
    SEG.append(dict(base=np.asarray(base.convert('RGB')), vis=vis, box=box, dur=dur, zoom=zoom, pan=pan))

def card_visual(img, maxw, maxh, pad=24, r=30):
    im = img.copy(); im.thumbnail((maxw - 2 * pad, maxh - 2 * pad), Image.LANCZOS)
    card = Image.new('RGB', (im.width + 2 * pad, im.height + 2 * pad), WHITE)
    card.paste(im, (pad, pad))
    return rounded(card, r)

def text_slide(bgimg, title, body_lines, side_img=None, dur=8.0, title_col=YEL):
    base = blurred_bg(bgimg, 0.55); d = ImageDraw.Draw(base)
    x0 = 90; maxw = 1000 if side_img is not None else 1600
    f1 = fit_font(title, maxw, 84)
    d.text((x0, 140), title, font=f1, fill=title_col)
    d.rectangle([x0, 250, x0 + 160, 258], fill=GREEN)
    y = 300; f2 = font(46)
    for para in body_lines:
        for ln in wrap(para, f2, maxw):
            d.text((x0, y), ln, font=f2, fill=WHITE); y += 70
        y += 24
    footer(base)
    if side_img is not None:
        vis = card_visual(side_img, 720, 800)
        add(base, dur, vis, (1150, 110, 720, 800))
    else:
        add(base, dur)

def title_card(key, pages_for_collage, dur=4.5):
    hi, en, col = CAT[key]
    base = Image.new('RGB', (W, H), col)
    # collage strip of product pages
    strip = Image.new('RGB', (W, 420), (255, 255, 255))
    x = 0
    for n in pages_for_collage:
        p = page(n); p.thumbnail((400, 450)); strip.paste(p, (x, 0)); x += p.width
        if x > W: break
    base.paste(strip.crop((0, 0, W, 420)), (0, 560))
    d = ImageDraw.Draw(base)
    d.text((W // 2, 210), hi, font=fit_font(hi, 1700, 120), fill=WHITE, anchor='mm')
    d.text((W // 2, 345), en, font=fit_font(en, 1600, 64), fill=YEL, anchor='mm')
    d.text((W // 2, 450), 'मॉडर्न एग्रीजेनेटिक्स लिमिटेड की रेंज', font=font(44), fill=WHITE, anchor='mm')
    footer(base)
    add(base, dur)

FORM = [('WDG', 'वॉटर डिस्पर्सिबल ग्रेन्यूल्स (दाने)'), ('WSG', 'वॉटर सॉल्यूबल ग्रेन्यूल्स (घुलनशील दाने)'),
        ('EC', 'इमल्सीफ़ायबल कंसन्ट्रेट (तरल)'), ('SC', 'सस्पेंशन कंसन्ट्रेट (तरल)'), ('OD', 'ऑयल डिस्पर्शन (तरल)'),
        ('SP', 'सॉल्यूबल पाउडर (घुलनशील पाउडर)'), ('WG', 'वॉटर डिस्पर्सिबल ग्रेन्यूल्स (दाने)'), ('GR', 'ग्रेन्यूल्स (दानेदार)'),
        ('FS', 'बीज उपचार हेतु फ़्लोएबल घोल'), ('SL', 'सॉल्यूबल लिक्विड (घुलनशील तरल)'), ('ZC', 'ZC मिश्रित तरल फ़ॉर्मूलेशन'),
        ('CS', 'कैप्सूल सस्पेंशन (तरल)'), ('WP', 'वेटेबल पाउडर (पाउडर)'), ('WS', 'बीज उपचार हेतु पाउडर'),
        ('SG', 'सॉल्यूबल ग्रेन्यूल्स (घुलनशील दाने)'), ('AS', 'एक्वियस सॉल्यूशन (तरल)'), ('EW', 'इमल्शन, ऑयल इन वॉटर (तरल)')]
def formulation(comp):
    import re
    toks = re.findall(r'[A-Z]{2,3}', comp.replace('S.L.', 'SL'))
    for code, desc in FORM:
        if code in toks[-2:]: return f'{code} – {desc}'
    return None

def product_slide(p, key, idx, total, visual, hero):
    name, hname, comp, pack = p
    hi, en, col = CAT[key]
    base = blurred_bg(visual, 0.35)
    d = ImageDraw.Draw(base)
    # right info panel
    px, py, pw, ph = 1010, 70, 860, 900
    panel = Image.new('RGBA', (pw, ph), (255, 255, 255, 240))
    base.paste(rounded(panel.convert('RGB'), 36), (px, py), rounded(panel.convert('RGB'), 36))
    x = px + 50; y = py + 44
    chip(d, (x, y), f'{hi.split(",")[0]}  •  {idx}/{total}', font(34), col)
    y += 110
    fN = fit_font(name, pw - 100, 96, 48)
    d.text((x, y), name, font=fN, fill=col); y += fN.size + 34
    d.text((x, y), hname, font=fit_font(hname, pw - 100, 60, 36), fill=(40, 40, 40)); y += 100
    d.rectangle([x, y, x + 120, y + 6], fill=GREEN); y += 36
    d.text((x, y), 'तकनीकी संरचना', font=font(32), fill=(120, 120, 120)); y += 52
    fc = font(44 if len(comp) < 60 else 38)
    for ln in wrap(comp, fc, pw - 100)[:4]:
        d.text((x, y), ln, font=fc, fill=(20, 20, 20)); y += int(fc.size * 1.45)
    fm = formulation(comp)
    if fm:
        y += 8; d.text((x, y), 'फ़ॉर्मूलेशन', font=font(32), fill=(120, 120, 120)); y += 52
        d.text((x, y), fm, font=fit_font(fm, pw - 100, 38, 28), fill=(20, 20, 20)); y += 60
    y += 26
    d.text((x, y), 'पैकिंग', font=font(32), fill=(120, 120, 120)); y += 52
    fp = font(38)
    for ln in wrap(pack, fp, pw - 100)[:3]:
        d.text((x, y), ln, font=fp, fill=(20, 20, 20)); y += 56
    footer(base)
    vis = card_visual(visual, 900, 900 if hero else 900)
    bx = 60 + (900 - vis.width) // 2; by = 70 + (900 - vis.height) // 2
    add(base, 4.6 if hero else 3.7, vis, (bx, by, vis.width, vis.height))

def grid_overview(n, items, key):
    hi, en, col = CAT[key]
    pg = page(n)
    base = blurred_bg(pg, 0.5); d = ImageDraw.Draw(base)
    chip(d, (1060, 120), hi.split(',')[0], font(40), col)
    y = 250
    for it in items:
        d.text((1060, y), '• ' + it[0], font=fit_font('• ' + it[0], 780, 64, 40), fill=WHITE)
        d.text((1100, y + 78), it[1], font=font(40), fill=YEL)
        y += 170
    footer(base)
    vis = card_visual(pg, 900, 900)
    add(base, 3.0, vis, (60 + (900 - vis.width) // 2, 70 + (900 - vis.height) // 2, vis.width, vis.height))

# columns of a 4-product grid page (fractions of page width), product-image band
COLS = [(0.015, 0.240), (0.258, 0.482), (0.500, 0.724), (0.743, 0.967)]
def grid_crop(pg, i):
    w, h = pg.size; a, b = COLS[i]
    return pg.crop((int(a * w), int(0.135 * h), int(b * w), int(0.815 * h)))

def section_of(n):
    return 'ins' if n <= 23 else 'fun' if n <= 31 else 'pgr' if n <= 43 else 'her'

def build():
    data = json.load(open(os.path.join(ROOT, 'brochure', 'products.json')))
    # --- intro
    cover = page(1)
    base = blurred_bg(cover, 0.4); d = ImageDraw.Draw(base)
    d.text((1000, 330), 'हमारे उत्पाद', font=font(110), fill=WHITE)
    d.text((1000, 480), 'एक परिचय', font=font(110), fill=YEL)
    d.text((1000, 650), 'Finest Products, Finest Agriculture', font=font(46), fill=WHITE)
    footer(base)
    vis = card_visual(cover, 820, 900)
    add(base, 6.0, vis, (60 + (900 - vis.width) // 2, 70 + (900 - vis.height) // 2, vis.width, vis.height))
    text_slide(page(2), 'मॉडर्न एग्रीजेनेटिक्स लिमिटेड', [
        'कीटनाशक • फफूंदनाशक • खरपतवारनाशक',
        'जैविक उर्वरक • सूक्ष्म पोषक तत्व • पौध विकास नियामक (PGR)',
        'खेती की हर ज़रूरत के लिए एक भरोसेमंद नाम।'], page(2), 7.0)
    text_slide(page(2), 'हमारे बारे में', [
        '2014 में भारतीय कृषि क्षेत्र में कदम रखने के बाद, आज मॉडर्न एग्रीजेनेटिक्स कृषि इनपुट उद्योग के प्रमुख नामों में से एक है।',
        'हमारा लक्ष्य: भारतीय कृषि की उत्पादकता बढ़ाना और किसानों का जीवन स्तर बेहतर बनाना।'], None, 9.0)
    text_slide(page(4), 'निर्माण इकाई और गुणवत्ता नियंत्रण', [
        'हमारा प्लांट सख़्त सुरक्षा नियमों, सावधानीपूर्वक जाँच और हर प्रक्रिया के स्पष्ट चरणों पर चलता है।',
        'हर बैच की गुणवत्ता जाँची जाती है; पैकिंग और फिलिंग लाइनें साफ़ और नियंत्रित तरीके से चलती हैं।'], page(4), 9.0)
    text_slide(page(5), 'एग्री केयर गतिविधियाँ', [
        'कई राज्यों में गाँव-गाँव किसान बैठकें, जहाँ कीट और रोग की समस्याओं को समय पर पहचानने की जानकारी दी जाती है।',
        'पौधों में पोषक तत्वों की कमी और आधुनिक, असरदार खेती तकनीकों के बारे में जागरूकता।'], page(5), 9.0)
    # --- products by section
    sections = ['ins', 'fun', 'pgr', 'her']
    for key in sections:
        pages = [e for e in data if section_of(e['page']) == key]
        total = sum(4 if 'grid' in e else 1 for e in pages)
        title_card(key, [e['page'] for e in pages if 'hero' in e][:5])
        idx = 0
        for e in pages:
            pg = page(e['page'])
            if 'hero' in e:
                idx += 1; product_slide(e['hero'], key, idx, total, pg, True)
            else:
                grid_overview(e['page'], e['grid'], key)
                for i, it in enumerate(e['grid']):
                    idx += 1; product_slide(it, key, idx, total, grid_crop(pg, i), False)
    # --- outro
    base = Image.new('RGB', (W, H), WHITE); d = ImageDraw.Draw(base)
    lg = LOGO.copy(); lg.thumbnail((900, 300)); base.paste(lg, ((W - lg.width) // 2, 90), lg)
    d.text((W // 2, 440), 'Finest Products, Finest Agriculture', font=font(54), fill=DGREEN, anchor='mm')
    chip(d, (W // 2, 520), 'आज ही अपने नज़दीकी कृषि केंद्र से माँगिए!', font(52), RED, anchor_left=False)
    d.text((W // 2, 700), 'Modernagrigenetics.in', font=font(60), fill=(20, 20, 20), anchor='mm')
    d.text((W // 2, 790), '8349990003  |  0731-4647622', font=font(60), fill=RED, anchor='mm')
    d.text((W // 2, 880), 'MZ-101, सोनम प्लाज़ा, नवलखा, इंदौर (म.प्र.)', font=font(38), fill=(80, 80, 80), anchor='mm')
    d.text((W // 2, 990), 'उपयोग से पहले उत्पाद का लेबल और पर्चा ध्यान से पढ़ें।', font=font(34), fill=(120, 120, 120), anchor='mm')
    add(base, 9.0, zoom=(1.0, 1.0))

def frame(seg, t):
    base = seg['base']
    if seg['vis'] is None:
        z0, z1 = seg['zoom']; z = z0 + (z1 - z0) * (t / seg['dur'])
        if abs(z - 1) < 1e-3: return base
        im = Image.fromarray(base); cw, ch = W / z, H / z
        x, y = (W - cw) / 2, (H - ch) / 2
        return np.asarray(im.resize((W, H), Image.BILINEAR, box=(x, y, x + cw, y + ch)))
    out = Image.fromarray(base.copy())
    bx, by, bw, bh = seg['box']; vis = seg['vis']
    z = 1.0 + 0.05 * (t / seg['dur'])
    nw, nh = int(vis.width * z), int(vis.height * z)
    v = vis.resize((nw, nh), Image.BILINEAR)
    out.paste(v, (bx + (bw - nw) // 2, by + (bh - nh) // 2), v)
    return np.asarray(out)

def render():
    total = sum(s['dur'] for s in SEG) - XF * (len(SEG) - 1)
    print(f'{len(SEG)} segments, {total:.1f} s', flush=True)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-maxrate', '6M', '-bufsize', '12M',
                          '-pix_fmt', 'yuv420p', OUT + '.video.mp4'], stdin=subprocess.PIPE)
    starts, t = [], 0.0
    for s in SEG: starts.append(t); t += s['dur'] - XF
    n = int(round(total * FPS))
    k = 0
    for f in range(n):
        tt = f / FPS
        while k + 1 < len(SEG) and tt >= starts[k + 1]: k += 1
        a = frame(SEG[k], tt - starts[k])
        if k + 1 < len(SEG) and tt >= starts[k + 1] - 0 and False: pass
        # crossfade with next segment during the last XF seconds
        if k + 1 < len(SEG):
            nxt = starts[k + 1]
            if tt >= nxt:  # handled by k advance
                pass
        if k > 0 and tt - starts[k] < XF:
            al = (tt - starts[k]) / XF
            prev = frame(SEG[k - 1], tt - starts[k - 1])
            a = (a.astype(np.float32) * al + prev.astype(np.float32) * (1 - al)).astype(np.uint8)
        p.stdin.write(np.ascontiguousarray(a).tobytes())
        if f % 500 == 0: print(f'{f}/{n}', flush=True)
    p.stdin.close(); p.wait()
    return total

def music(dur, path):
    sr = 44100; N = int(dur * sr) + sr
    t = np.arange(N) / sr
    out = np.zeros(N, np.float32)
    bpm = 84; beat = 60 / bpm; bar = 4 * beat
    # C  G  Am  F  (pleasant, neutral)
    chords = [[261.63, 329.63, 392.0], [196.0, 246.94, 293.66], [220.0, 261.63, 329.63], [174.61, 220.0, 261.63]]
    nb = int(dur / bar) + 2
    for b in range(nb):
        ch = chords[b % 4]; s0 = int(b * bar * sr); s1 = min(N, int((b + 1) * bar * sr) + int(0.6 * sr))
        if s0 >= N: break
        tt = t[s0:s1] - t[s0]
        env = np.minimum(1, tt / 0.8) * np.exp(-np.maximum(0, tt - bar) * 4)
        for fr in ch:
            out[s0:s1] += 0.05 * env * (np.sin(2 * np.pi * fr / 2 * tt) + 0.3 * np.sin(2 * np.pi * fr * tt))
        out[s0:s1] += 0.06 * env * np.sin(2 * np.pi * ch[0] / 4 * tt)
        # soft plucked arpeggio (8ths)
        arp = [ch[0] * 2, ch[1] * 2, ch[2] * 2, ch[1] * 2]
        for i in range(8):
            a0 = s0 + int(i * beat / 2 * sr); a1 = min(N, a0 + int(1.2 * sr))
            if a0 >= N: break
            ta = t[a0:a1] - t[a0]; fr = arp[i % 4]
            out[a0:a1] += 0.045 * np.exp(-ta * 3.5) * (np.sin(2 * np.pi * fr * ta) + 0.25 * np.sin(4 * np.pi * fr * ta))
    out = out[:int(dur * sr)]
    fade = int(3 * sr); out[-fade:] *= np.linspace(1, 0, fade); out[:sr] *= np.linspace(0, 1, sr)
    out = out / (np.abs(out).max() + 1e-9) * 0.5
    pcm = (out * 32767).astype(np.int16)
    import wave
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())

if __name__ == '__main__':
    build()
    if os.environ.get('PREVIEW'):
        # write one still per segment kind for checking
        for i in [int(x) for x in os.environ['PREVIEW'].split(',')]:
            Image.fromarray(frame(SEG[i], SEG[i]['dur'] / 2)).save(f'{OUT}_seg{i}.png')
        print(len(SEG), sum(s['dur'] for s in SEG) - XF * (len(SEG) - 1)); sys.exit()
    total = render()
    music(total, OUT + '.music.wav')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', OUT + '.video.mp4', '-i', OUT + '.music.wav', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', OUT], check=True)
    os.remove(OUT + '.video.mp4'); os.remove(OUT + '.music.wav')
    print('done', OUT)
