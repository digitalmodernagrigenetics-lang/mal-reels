#!/usr/bin/env python3
"""Short (~4 min) 16:9 video: a Modern Agrigenetics sales officer introduces the company and
its range to farmers. The officer's lines appear as on-screen speech (ready for a voiceover).

Usage: python3 brochure/make_officer_video.py <pages_dir_200dpi> <out.mp4>
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_brochure_video as M
from PIL import Image, ImageDraw

W, H = M.W, M.H
font, page, wrap = M.font, M.page, M.wrap
DG = (18, 96, 40)
SCRIPT = []  # (section, line) for the voiceover script file

def speech(d, base, line):
    x0, y0, x1, y1 = 60, 838, W - 60, 990
    box = Image.new('RGB', (x1 - x0, y1 - y0), DG)
    base.paste(M.rounded(box, 28), (x0, y0), M.rounded(box, 28))
    M.chip(d, (x0 + 28, y0 - 30), 'सेल्स ऑफिसर • मॉडर्न एग्रीजेनेटिक्स', font(30), M.YEL, fg=(20, 20, 20), pady=10)
    f = font(42); lines = wrap(line, f, x1 - x0 - 80)
    if len(lines) > 2:
        f = font(36); lines = wrap(line, f, x1 - x0 - 80)
    ty = y0 + (y1 - y0) // 2 - (len(lines) * int(f.size * 1.35)) // 2 + 8
    for ln in lines[:3]:
        d.text((x0 + 40, ty), ln, font=f, fill=M.WHITE); ty += int(f.size * 1.35)

def slide(visual, line, sec, dur, title=None, sub=None, info=None, col=M.DGREEN):
    SCRIPT.append((sec, line))
    base = M.blurred_bg(visual, 0.45); d = ImageDraw.Draw(base)
    vis = M.card_visual(visual, 760, 720)
    box = (60 + (820 - vis.width) // 2, 50 + (740 - vis.height) // 2, vis.width, vis.height)
    x = 960; y = 110
    if info:
        name, hname, comp, pack = info
        panel = Image.new('RGB', (900, 660), M.WHITE)
        base.paste(M.rounded(panel, 32), (x - 20, 60), M.rounded(panel, 32))
        M.chip(d, (x + 20, 90), sub, font(32), col)
        y = 180
        fN = M.fit_font(name, 820, 88, 44); d.text((x + 20, y), name, font=fN, fill=col); y += fN.size + 30
        d.text((x + 20, y), hname, font=M.fit_font(hname, 820, 56, 34), fill=(40, 40, 40)); y += 90
        d.rectangle([x + 20, y, x + 140, y + 6], fill=M.GREEN); y += 30
        fc = font(40 if len(comp) < 60 else 34)
        for ln in wrap(comp, fc, 820)[:3]:
            d.text((x + 20, y), ln, font=fc, fill=(20, 20, 20)); y += int(fc.size * 1.4)
        y += 20
        d.text((x + 20, y), 'पैकिंग', font=font(30), fill=(120, 120, 120)); y += 46
        for ln in wrap(pack, font(34), 820)[:2]:
            d.text((x + 20, y), ln, font=font(34), fill=(20, 20, 20)); y += 50
    elif title:
        ft = M.fit_font(title, 880, 84, 44)
        for ln in wrap(title, ft, 880):
            d.text((x, y + 120), ln, font=ft, fill=M.YEL); y += int(ft.size * 1.3)
        if sub:
            d.text((x, y + 160), sub, font=M.fit_font(sub, 880, 48, 30), fill=M.WHITE)
    speech(d, base, line)
    M.footer(base)
    M.add(base, dur, vis, box)

def cat_card(key, heroes, line, dur=5.0):
    hi, en, col = M.CAT[key]
    SCRIPT.append((hi, line))
    base = Image.new('RGB', (W, H), col)
    strip = Image.new('RGB', (W, 400), M.WHITE); x = 0
    for n in heroes:
        p = page(n); p.thumbnail((380, 430)); strip.paste(p, (x, 0)); x += p.width
        if x > W: break
    base.paste(strip.crop((0, 0, W, 400)), (0, 380))
    d = ImageDraw.Draw(base)
    d.text((W // 2, 150), hi, font=M.fit_font(hi, 1700, 110), fill=M.WHITE, anchor='mm')
    d.text((W // 2, 280), en, font=M.fit_font(en, 1600, 58), fill=M.YEL, anchor='mm')
    speech(d, base, line)
    M.footer(base)
    M.add(base, dur)

GRIDP = ['इस रेंज में हैं:', 'इसके अलावा:', 'और भी भरोसेमंद नाम:', 'साथ ही:', 'इनके साथ:']
OPENERS = ['ये है', 'और ये है', 'अब देखिए', 'ये रहा', 'और ये']

def build():
    data = json.load(open(os.path.join(M.ROOT, 'brochure', 'products.json')))
    sec0 = 'परिचय'
    slide(page(1), 'राम-राम किसान भाइयों! मैं हूँ मॉडर्न एग्रीजेनेटिक्स लिमिटेड, इंदौर से आपका सेल्स ऑफिसर।', sec0, 7.0,
          'मॉडर्न एग्रीजेनेटिक्स लिमिटेड', 'Finest Products, Finest Agriculture')
    slide(page(2), 'साल ख़त्म होने को है, तो सोचा आज आपको अपनी कंपनी से और इस साल के अपने उत्पादों से मिलवा दूँ।', sec0, 7.5,
          'साल 2026 का सफ़र', 'आपके खेत तक पहुँचे 123 उत्पाद')
    slide(page(1), '2014 से हम किसानों के साथ हैं। कीटनाशक हो, फफूंदनाशक हो, खरपतवारनाशक हो या खाद और पोषण: खेती की हर ज़रूरत एक ही जगह।', sec0, 8.0,
          '2014 से किसानों के साथ', 'कीटनाशक • फफूंदनाशक • खरपतवारनाशक • पोषण')
    slide(page(4), 'हमारे प्लांट में हर बैच जाँच के बाद ही बाहर निकलता है, ताकि आपके खेत तक भरोसे का माल पहुँचे।', sec0, 7.5,
          'हर बैच की जाँच', 'निर्माण इकाई और गुणवत्ता नियंत्रण')
    slide(page(5), 'और हम सिर्फ़ माल नहीं बेचते: गाँव-गाँव किसान बैठकें करके कीट, रोग और पोषण की सही जानकारी भी देते हैं।', sec0, 8.0,
          'गाँव-गाँव किसान बैठकें', 'एग्री केयर गतिविधियाँ')
    lines = {
        'ins': 'तो शुरू करते हैं कीटों से। इल्ली हो, माहू हो या सफ़ेद मक्खी: हमारे पास है 48 कीटनाशकों की रेंज।',
        'fun': 'मौसम बदला, नमी बढ़ी और पत्तों पर धब्बे दिखे? उसके लिए हैं हमारे 20 फफूंदनाशक।',
        'pgr': 'पौधे को ताक़त और सही पोषण चाहिए। इसके लिए 30 PGR, बायो स्टिमुलेंट, जैविक खाद और घुलनशील उर्वरक।',
        'her': 'और खेत के अनचाहे मेहमान, यानी खरपतवार के लिए, हमारे 25 खरपतवारनाशक।',
    }
    k = 0; g = 0
    for key in ['ins', 'fun', 'pgr', 'her']:
        hi, en, col = M.CAT[key]; short = hi.split(',')[0]
        pages = [e for e in data if M.section_of(e['page']) == key]
        cat_card(key, [e['page'] for e in pages if 'hero' in e][:5], lines[key])
        for e in pages:
            pg = page(e['page'])
            if 'hero' in e:
                h = e['hero']; line = f'{OPENERS[k % len(OPENERS)]} {h[1]}।'; k += 1
                slide(pg, line, hi, 4.2, info=h, sub=short, col=col)
            else:
                names = [it[1] for it in e['grid']]
                line = GRIDP[g % len(GRIDP)] + ' ' + ', '.join(names[:-1]) + ' और ' + names[-1] + '।'; g += 1
                slide(pg, line, hi, 3.6, title=' • '.join(it[0] for it in e['grid']), sub=short)
    s = 'समापन'
    slide(page(35), 'किसान भाइयों, इस साल आपके भरोसे के लिए दिल से धन्यवाद। नए साल 2027 में हम और अपग्रेड होकर, और बेहतर उत्पाद और सेवा के साथ आएँगे।', s, 9.0,
          'धन्यवाद 2026 • स्वागत 2027', 'और बेहतर उत्पाद, और बेहतर सेवा')
    slide(page(2), 'कोई भी उत्पाद लेने से पहले लेबल ज़रूर पढ़ें और अपने नज़दीकी कृषि केंद्र से सलाह लें। आपको और आपके परिवार को नया साल मुबारक!', s, 8.0,
          'नया साल 2027 मुबारक हो!', 'लेबल पढ़ें • सलाह लें')
    # contact card (no speech)
    base = Image.new('RGB', (W, H), M.WHITE); d = ImageDraw.Draw(base)
    lg = M.LOGO.copy(); lg.thumbnail((900, 300)); base.paste(lg, ((W - lg.width) // 2, 110), lg)
    d.text((W // 2, 460), 'नया साल 2027 मुबारक हो!', font=font(64), fill=M.DGREEN, anchor='mm')
    M.chip(d, (W // 2, 540), 'आज ही अपने नज़दीकी कृषि केंद्र से माँगिए!', font(52), M.RED, anchor_left=False)
    d.text((W // 2, 720), 'Modernagrigenetics.in', font=font(60), fill=(20, 20, 20), anchor='mm')
    d.text((W // 2, 810), '8349990003  |  0731-4647622', font=font(60), fill=M.RED, anchor='mm')
    d.text((W // 2, 900), 'Finest Products, Finest Agriculture  •  इंदौर (म.प्र.)', font=font(38), fill=(80, 80, 80), anchor='mm')
    M.add(base, 7.0, zoom=(1.0, 1.0))

if __name__ == '__main__':
    build()
    with open(os.path.join(M.ROOT, 'brochure', 'script_sales_officer_hi.md'), 'w') as f:
        f.write('# सेल्स ऑफिसर वॉयसओवर स्क्रिप्ट (वीडियो की हर स्लाइड की एक लाइन, उसी क्रम में)\n\n')
        last = None
        for sec, line in SCRIPT:
            if sec != last: f.write(f'\n## {sec}\n'); last = sec
            f.write(f'- {line}\n')
    if os.environ.get('PREVIEW'):
        for i in [int(x) for x in os.environ['PREVIEW'].split(',')]:
            Image.fromarray(M.frame(M.SEG[i], M.SEG[i]['dur'] / 2)).save(f'{M.OUT}_seg{i}.png')
        print(len(M.SEG), sum(s['dur'] for s in M.SEG) - M.XF * (len(M.SEG) - 1)); sys.exit()
    total = M.render()
    M.music(total, M.OUT + '.music.wav')
    import subprocess
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', M.OUT + '.video.mp4', '-i', M.OUT + '.music.wav', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', M.OUT], check=True)
    os.remove(M.OUT + '.video.mp4'); os.remove(M.OUT + '.music.wav')
    print('done', M.OUT)
