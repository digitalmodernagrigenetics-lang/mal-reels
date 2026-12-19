"""Make a branded 9:16 testimonial reel for Modern Agrigenetics.
Usage: python3 tools/reel_maker.py <day>   (run from repo root)  -> out/day<NN>.mp4 and out/day<NN>_caption.txt
"""
import json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda p: os.path.join(ROOT, 'assets', p)
FB, POP = A('FreeSansBold.ttf'), A('Poppins-Bold.ttf')
ENC = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-maxrate', '3500k', '-bufsize', '7000k', '-pix_fmt', 'yuv420p', '-r', str(FPS),
       '-video_track_timescale', '15360', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-ac', '2']
GREEN, YEL, RED = (20, 140, 40), (255, 214, 0), (210, 20, 20)
_f = {}
def font(sz, p=FB):
    if (sz, p) not in _f: _f[(sz, p)] = ImageFont.truetype(p, sz, layout_engine=ImageFont.Layout.RAQM)
    return _f[(sz, p)]
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_back(t):
    t = clamp(t); c1 = 1.70158; return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2

def text(txt, sz, fill, stroke=0, sfill=(0, 0, 0), p=FB, shadow=True):
    f = font(sz, p); l, t, r, b = f.getbbox(txt, stroke_width=stroke); pad = 24
    im = Image.new('RGBA', (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    if shadow:
        s = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(s).text((pad - l + 5, pad - t + 8), txt, font=f, fill=(0, 0, 0, 160), stroke_width=stroke, stroke_fill=(0, 0, 0, 160))
        im.alpha_composite(s.filter(ImageFilter.GaussianBlur(5)))
    ImageDraw.Draw(im).text((pad - l, pad - t), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    return im
def pill(w, h, col, r=None, outline=None, ow=0):
    im = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), radius=r or h // 2, fill=col, outline=outline, width=ow); return im
def box(txt, sz, fg, bg, padx=40, pady=16, outline=None, r=24, p=FB):
    t = text(txt, sz, fg, p=p, shadow=False)
    b = pill(t.width + 2 * padx, t.height + 2 * pady, bg, r=r, outline=outline, ow=6 if outline else 0)
    b.alpha_composite(t, (padx, pady)); return b
def paste(c, im, cx, cy, s=1.0, a=1.0, rot=0):
    if s <= 0.01 or a <= 0.01: return
    if s != 1: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if a < 1: im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
    c.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
def slam(c, im, cx, cy, t0, t, dur=0.28, rot=0, big=2.3):
    k = clamp((t - t0) / dur)
    if k <= 0: return
    s = big - (big - 1) * ease_out(k)
    paste(c, im, cx, cy, s, clamp(k * 2.5), rot)

LOGO = Image.open(A('logo.png')).convert('RGB')
def logo_pill(h=150, w=None):
    lg = LOGO.resize((int(LOGO.width * (h - 24) / LOGO.height), h - 24), Image.LANCZOS).convert('RGBA')
    p = pill(w or lg.width + 40, h, (255, 255, 255, 245), r=28); p.alpha_composite(lg, ((p.width - lg.width) // 2, 12)); return p

def cover_bg(frame_rgb, blur=True, dark=0.35):
    h, w = frame_rgb.shape[:2]; s = max(W / w, H / h)
    f = cv2.resize(frame_rgb, (int(w * s) + 1, int(h * s) + 1)); y0 = (f.shape[0] - H) // 2; x0 = (f.shape[1] - W) // 2
    f = f[y0:y0 + H, x0:x0 + W]
    if blur: f = cv2.GaussianBlur(cv2.resize(f, (W // 4, H // 4)), (0, 0), 6); f = cv2.resize(f, (W, H))
    return cv2.convertScaleAbs(f, alpha=1 - dark)

# ---------- static overlay for main part ----------
FG_TOP, FG_BOT = 360, 1540   # area for the actual video
def overlay_png(it, path):
    c = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    # top band
    d.rectangle((0, 0, W, 330), fill=(0, 0, 0, 120))
    paste(c, logo_pill(130), 250, 95)
    tag = box('किसान की ज़ुबानी', 52, (20, 20, 20), YEL + (255,), r=20)
    paste(c, tag, 790, 95)
    hk = text(it['hook'], 74 if len(it['hook']) < 22 else 64, (255, 255, 255), 5, (0, 70, 0))
    paste(c, hk, W / 2, 250)
    # bottom lower-third
    d.rectangle((0, 1560, W, H), fill=(0, 0, 0, 140))
    name = it['farmer'] + (f'  •  {it["state"]}' if it['state'] and it['state'] not in it['farmer'] else '')
    nb = box(name, 58, (255, 255, 255), GREEN + (245,), outline=YEL + (255,), r=26)
    paste(c, nb, W / 2, 1640)
    if it['products']:
        chips = [box(p, 44, (20, 20, 20), YEL + (255,), padx=28, pady=10, r=18) for p in it['products']]
        lab = text('उत्पाद:', 44, (255, 255, 255), 3, shadow=False)
        tot = lab.width + sum(ch.width + 16 for ch in chips); x = (W - tot) / 2
        c.alpha_composite(lab, (int(x), 1745 - lab.height // 2)); x += lab.width + 8
        for ch in chips: c.alpha_composite(ch, (int(x), 1745 - ch.height // 2)); x += ch.width + 16
        cy = 1850
    else:
        cy = 1790
    ct = text('📞 8349990003  |  Modernagrigenetics.in'.replace('📞 ', ''), 42, (255, 255, 255), 0, p=POP)
    paste(c, ct, W / 2, cy)
    c.save(path)

# ---------- music / sfx ----------
SR = 44100
def sfx_wav(path, dur, hits):
    n = int(dur * SR); out = np.zeros(n); rng = np.random.default_rng(1); t_all = np.arange(n) / SR
    def add(sig, t, g):
        i = int(t * SR); e = min(n, i + len(sig))
        if i < n: out[i:e] += sig[:e - i] * g
    tt = np.arange(int(0.9 * SR)) / SR
    impact = np.sin(2 * np.pi * (40 + 60 * np.exp(-tt * 12)) * tt) * np.exp(-tt * 4)
    L = int(0.4 * SR); tw = np.arange(L) / SR
    whoosh = np.convolve(rng.standard_normal(L), np.ones(30) / 30, 'same') * np.sin(np.pi * tw / 0.4) ** 2 * 2
    beat = 60 / 128
    tk = np.arange(int(0.3 * SR)) / SR; kick = np.sin(2 * np.pi * np.cumsum(50 + 110 * np.exp(-tk * 30)) / SR) * np.exp(-tk * 9)
    k = 0.0
    while k < dur: add(kick, k, 0.5); k += beat
    pad = sum(np.sin(2 * np.pi * f * t_all) for f in (220, 277.2, 329.6)) * 0.05
    out += pad * np.minimum(1, t_all * 2) * np.minimum(1, (dur - t_all) * 2)
    for h in hits: add(whoosh, max(0, h - 0.3), 0.5); add(impact, h, 0.9)
    out /= max(1e-6, np.abs(out).max()) * 1.4
    pcm = (np.repeat(out[:, None], 2, 1) * 32767).astype(np.int16)
    import wave
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

def encode_frames(gen, n, wav, outp):
    tmp = outp + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-map', '0:v', '-map', '1:a', '-shortest', *ENC, tmp], stdin=subprocess.PIPE)
    for k in range(n): p.stdin.write(gen(k / FPS).convert('RGB').tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, outp)

def first_frame(it):
    src = os.path.join(ROOT, it['file'])
    if src.lower().endswith(('.jpg', '.jpeg', '.png')): return cv2.cvtColor(cv2.imread(src), cv2.COLOR_BGR2RGB)
    cap = cv2.VideoCapture(src); n = cap.get(cv2.CAP_PROP_FRAME_COUNT); cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * 0.15))
    ok, f = cap.read(); return cv2.cvtColor(f, cv2.COLOR_BGR2RGB)

def intro(it, outp, wav):
    dur = 2.4; fr = first_frame(it); bg = Image.fromarray(cover_bg(fr)).convert('RGBA')
    h, w = fr.shape[:2]; s = min(860 / w, 900 / h); thumb = Image.fromarray(cv2.resize(fr, (int(w * s), int(h * s)))).convert('RGBA')
    tb = pill(thumb.width + 20, thumb.height + 20, (255, 255, 255, 255), r=30); tb.alpha_composite(thumb, (10, 10))
    l1 = box('असली किसान • असली नतीजे', 64, (255, 255, 255), RED + (245,), outline=YEL + (255,))
    hk = text(it['hook'], 92 if len(it['hook']) < 20 else 78, YEL, 7, (0, 60, 0))
    nm = box(it['farmer'] + (f', {it["state"]}' if it['state'] and it['state'] not in it['farmer'] else ''), 60, (255, 255, 255), GREEN + (245,))
    def g(t):
        c = bg.copy(); z = 1 + 0.04 * t
        paste(c, logo_pill(130), W / 2, 130, ease_back(t / 0.4), clamp(t / 0.15))
        paste(c, tb, W / 2, 820, z * ease_back((t - 0.1) / 0.5), clamp((t - 0.1) / 0.2), rot=-2)
        slam(c, l1, W / 2, 1350, 0.35, t, rot=-2)
        slam(c, hk, W / 2, 1530, 0.75, t, big=2.8)
        slam(c, nm, W / 2, 1720, 1.15, t)
        if t < 0.12: c.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(255 * (1 - t / 0.12)))))
        if dur - t < 0.15:
            a = np.array(c.convert('RGB')); M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + (0.15 - (dur - t)) * 0.8)
            c = Image.fromarray(cv2.addWeighted(a, 0.5, cv2.warpAffine(a, M, (W, H), borderMode=cv2.BORDER_REFLECT), 0.5, 0)).convert('RGBA')
        return c
    sfx_wav(wav, dur, [0.0, 0.35, 0.75, 1.15]); encode_frames(g, int(dur * FPS), wav, outp)

def outro(it, outp, wav):
    dur = 3.0; fr = first_frame(it); bg = Image.fromarray(cover_bg(fr, dark=0.5)).convert('RGBA')
    lp = logo_pill(300, 900)
    tl = text('Finest Products, Finest Agriculture', 50, (255, 255, 255), 3, (0, 60, 0), p=POP)
    chips = [box(p, 60, (20, 20, 20), YEL + (255,), r=22) for p in it['products']]
    cta = pill(980, 220, RED + (245,), r=40, outline=YEL + (255,), ow=8)
    a1 = text('आज ही अपने नज़दीकी', 60, (255, 255, 255), shadow=False); a2 = text('कृषि केंद्र से माँगिए!', 80, (255, 230, 0), shadow=False)
    cta.alpha_composite(a1, ((980 - a1.width) // 2, 12)); cta.alpha_composite(a2, ((980 - a2.width) // 2, 92))
    info = pill(980, 240, (255, 255, 255, 245), r=34); ii = ImageDraw.Draw(info)
    ii.text((490, 70), 'Modernagrigenetics.in', font=font(56, POP), fill=(20, 20, 20), anchor='mm')
    ii.text((490, 170), '8349990003  |  0731-4647622', font=font(56, POP), fill=RED, anchor='mm')
    def g(t):
        c = bg.copy()
        slam(c, lp, W / 2, 330, 0.0, t, big=1.8)
        paste(c, tl, W / 2, 560, 1, ease_out((t - 0.3) / 0.4))
        x = W / 2 - (sum(ch.width for ch in chips) + 20 * (len(chips) - 1)) / 2
        for i, ch in enumerate(chips):
            slam(c, ch, x + ch.width / 2, 760, 0.5 + i * 0.25, t); x += ch.width + 20
        slam(c, cta, W / 2, 1060, 1.0, t, rot=-1)
        if t > 1.3: paste(c, cta, W / 2, 1060, 1 + 0.03 * math.sin((t - 1.3) * 8), 1, rot=-1)
        k = ease_out((t - 1.5) / 0.4); paste(c, info, W / 2, 1400 + (1 - k) * 150, 1, k)
        paste(c, text('Indore, Madhya Pradesh', 46, (255, 255, 255), 3, (0, 60, 0), p=POP), W / 2, 1620, 1, ease_out((t - 2.0) / 0.4))
        if t < 0.1: c.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(255 * (1 - t / 0.1)))))
        return c
    sfx_wav(wav, dur, [0.0, 0.5, 1.0]); encode_frames(g, int(dur * FPS), wav, outp)

def main_part(it, ov, outp, wav_for_photo):
    src = os.path.join(ROOT, it['file']); tmp = outp + '.tmp.mp4'
    box_h = FG_BOT - FG_TOP
    if src.lower().endswith(('.jpg', '.jpeg', '.png')):
        dur = 9.0; img = cv2.cvtColor(cv2.imread(src), cv2.COLOR_BGR2RGB); bg = cover_bg(img, dark=0.3)
        h, w = img.shape[:2]; s = min(1020 / w, box_h / h); fg = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        ovl = Image.open(ov).convert('RGBA')
        def g(t):
            z = 1 + 0.06 * t / dur; f2 = cv2.resize(fg, (int(fg.shape[1] * z), int(fg.shape[0] * z)))
            c = Image.fromarray(bg).convert('RGBA'); fi = Image.fromarray(f2).convert('RGBA')
            paste(c, pill(fi.width + 16, fi.height + 16, (255, 255, 255, 255), r=24), W / 2, (FG_TOP + FG_BOT) / 2)
            paste(c, fi, W / 2, (FG_TOP + FG_BOT) / 2); c.alpha_composite(ovl); return c
        sfx_wav(wav_for_photo, dur, [0.0]); encode_frames(g, int(dur * FPS), wav_for_photo, outp); return
    fc = (f"[0:v]fps={FPS},split=2[a][b];"
          f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},scale={W//4}:{H//4},boxblur=12:2,scale={W}:{H},eq=brightness=-0.18[bg];"
          f"[b]scale=w='min(1020,iw*{box_h}/ih)':h=-2:flags=lanczos,pad=iw+16:ih+16:8:8:white[fg];"
          f"[bg][fg]overlay=(W-w)/2:{FG_TOP}+({box_h}-h)/2[v1];[v1][1:v]overlay=0:0:shortest=1,format=yuv420p[v];"
          f"[0:a]aresample=44100,aformat=channel_layouts=stereo,dynaudnorm=f=150:g=15,volume=1.2[aout]")
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-loop', '1', '-framerate', str(FPS), '-i', ov, '-filter_complex', fc,
                    '-map', '[v]', '-map', '[aout]', '-t', f'{dur:.3f}', *ENC, tmp], check=True)
    os.replace(tmp, outp)

def caption(it):
    prods = ' + '.join(it['products']) if it['products'] else 'Modern Agrigenetics के उत्पाद'
    who = it['farmer'] + (f' ({it["state"]})' if it['state'] and it['state'] not in it['farmer'] else '')
    kind = {'testimonial': 'खुद बता रहे हैं अपना अनुभव', 'results': 'के खेत के असली नतीजे', 'demo': 'के खेत में लाइव डेमो',
            'before_after': 'के खेत में पहले और बाद का फ़र्क़', 'photo': 'के खेत की शानदार तस्वीर'}[it['kind']]
    if it['kind'] == 'demo' and 'डेमो' in it['farmer']: who_line = f'🎥 {prods} का लाइव डेमो'
    else: who_line = f'🌾 {who} {kind}'
    tags = ' '.join('#' + p.replace(' ', '') for p in it['products_en'])
    return (f"✅ {it['hook']}\n\n{who_line}\n🧪 इस्तेमाल किया: {prods}\n\n"
            f"असली किसान, असली खेत, असली नतीजे — यही है Modern Agrigenetics का भरोसा 💪\n\n"
            f"📍 आज ही अपने नज़दीकी कृषि केंद्र से माँगिए\n📞 8349990003 | 0731-4647622\n🌐 Modernagrigenetics.in\n"
            f"Modern Agrigenetics Ltd., Indore (M.P.)\n\n"
            f"#ModernAgrigenetics #KisanKiZubani #FarmerTestimonial #KisanBhai #Kheti #FarmingIndia #AgricultureIndia {tags}").strip()

def classic_main():
    day = int(sys.argv[1]); q = json.load(open(os.path.join(ROOT, 'queue.json')))
    it = next(x for x in q if x['day'] == day)
    wd = os.path.join(ROOT, 'out', f'work{day:02d}'); os.makedirs(wd, exist_ok=True)
    ov = os.path.join(wd, 'overlay.png'); overlay_png(it, ov)
    intro(it, os.path.join(wd, 'a.mp4'), os.path.join(wd, 'a.wav')); print('intro ok', flush=True)
    main_part(it, ov, os.path.join(wd, 'b.mp4'), os.path.join(wd, 'b.wav')); print('main ok', flush=True)
    outro(it, os.path.join(wd, 'c.mp4'), os.path.join(wd, 'c.wav')); print('outro ok', flush=True)
    lst = os.path.join(wd, 'list.txt'); open(lst, 'w').write(''.join(f"file '{os.path.join(wd, x)}'\n" for x in ('a.mp4', 'b.mp4', 'c.mp4')))
    final = os.path.join(ROOT, 'out', f'day{day:02d}.mp4'); tmp = final + '.tmp.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', tmp], check=True)
    os.replace(tmp, final)
    open(os.path.join(ROOT, 'out', f'day{day:02d}_caption.txt'), 'w').write(caption(it))
    print('done', final)


# ================= REEL CUT MODE (short, full-screen, only the main part) =================
# cuts.json: {"<day>": {"segments": [[start, end], ...], "subs": [[t0, t1, "text"], ...]}}  (subs in OUTPUT time)
def wrap_lines(txt, f, maxw):
    words, lines, cur = txt.split(), [], ''
    for w_ in words:
        t = (cur + ' ' + w_).strip()
        if f.getlength(t) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

_sub_cache = {}
def sub_img(txt):
    if txt in _sub_cache: return _sub_cache[txt]
    f = font(62); lines = wrap_lines(txt, f, 940)
    ims = [text(l, 62, (255, 255, 255), 6, (0, 0, 0), shadow=False) for l in lines]
    h = sum(i.height - 18 for i in ims) + 30; w = max(i.width for i in ims) + 40
    c = Image.new('RGBA', (w, h), (0, 0, 0, 0)); y = 15
    for i in ims: c.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height - 18
    _sub_cache[txt] = c; return c


# ---- word-by-word (karaoke) subtitles: cut["words"] = [[t0, t1, "word"], ...] in OUTPUT time ----
def kara_groups(words, maxw=4, gap=0.45):
    gs, cur = [], []
    for w_ in words:
        if cur and (len(cur) >= maxw or w_[0] - cur[-1][1] > gap or cur[-1][2][-1:] in '।?!'): gs.append(cur); cur = []
        cur.append(w_)
    if cur: gs.append(cur)
    out = []
    for i, g_ in enumerate(gs):
        t0 = g_[0][0]; t1 = gs[i + 1][0][0] if i + 1 < len(gs) and gs[i + 1][0][0] - g_[-1][1] < 0.8 else g_[-1][1] + 0.3
        out.append((t0, t1, [[a, b, x.rstrip('।,?.!')] for a, b, x in g_]))
    return out
_kc = {}
def kara_img(gi, words, act):
    key = (gi, act)
    if key in _kc: return _kc[key]
    f = font(76); sp = 22; ims = []
    for j, (_, _, wd) in enumerate(words):
        if j == act:
            t = text(wd, 76, (15, 15, 15), 0, shadow=False); b = pill(t.width + 10, t.height - 6, YEL + (255,), r=22)
            b.alpha_composite(t, (5, -3)); ims.append(b)
        else: ims.append(text(wd, 76, (255, 255, 255), 7, (0, 0, 0), shadow=False))
    lines, cur, cw = [], [], 0
    for im in ims:
        if cur and cw + im.width > 1000: lines.append(cur); cur, cw = [], 0
        cur.append(im); cw += im.width + sp
    lines.append(cur)
    lh = max(i.height for i in ims); Hh = lh * len(lines); c = Image.new('RGBA', (W, Hh + 20), (0, 0, 0, 0)); y = 10
    for ln in lines:
        tw = sum(i.width for i in ln) + sp * (len(ln) - 1); x = (W - tw) // 2
        for i in ln: c.alpha_composite(i, (x, y + (lh - i.height) // 2)); x += i.width + sp
        y += lh
    _kc[key] = c; return c

def promo_card(it, outp, wav):
    dur = 3.4; fr = first_frame(it); bg = Image.fromarray(cover_bg(fr, dark=0.45)).convert('RGBA')
    pk = Image.open(A('dhanwan_pack.jpg')).convert('RGBA'); pb = pill(pk.width + 24, pk.height + 24, (255, 255, 255, 255), r=30); pb.alpha_composite(pk, (12, 12))
    t1 = box('इस्तेमाल करें', 58, (255, 255, 255), RED + (245,), outline=YEL + (255,))
    t2 = text('मॉडर्न धनवान N प्लस', 96, YEL, 7, (0, 60, 0))
    pts = [box('✓ ' .replace('✓ ', '') + x, 52, (20, 20, 20), YEL + (255,), padx=30, pady=12, r=20) for x in ('माइकोराइजा टेक्नोलॉजी', 'मल्टी क्रॉप न्यूट्रिएंट', 'प्लांट ग्रोथ प्रमोटर')]
    def g(t):
        c = bg.copy()
        slam(c, t1, W / 2, 170, 0.0, t, rot=-2)
        paste(c, pb, W / 2, 720, ease_back((t - 0.15) / 0.5) * (1 + 0.02 * math.sin(t * 5)), clamp((t - 0.15) / 0.2), rot=-3)
        slam(c, t2, W / 2, 1180, 0.6, t, big=2.6)
        for i, pt in enumerate(pts):
            k = ease_out((t - 1.0 - i * 0.3) / 0.35); paste(c, pt, W / 2 + (1 - k) * 700, 1360 + i * 125, 1, k)
        if t < 0.1: c.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(255 * (1 - t / 0.1)))))
        return c
    sfx_wav(wav, dur, [0.0, 0.15, 0.6, 1.0, 1.3, 1.6]); encode_frames(g, int(dur * FPS), wav, outp)

def reel_cut(day):
    q = json.load(open(os.path.join(ROOT, 'queue.json'))); it = next(x for x in q if x['day'] == day)
    cut = json.load(open(os.path.join(ROOT, 'cuts.json')))[str(day)]
    segs, subs = cut['segments'], cut.get('subs', [])
    kgs = kara_groups(cut['words']) if cut.get('words') else None
    packs = cut.get('pack', []); PACK = Image.open(A('dhanwan_pack.jpg')).convert('RGBA') if packs else None
    if PACK: PACK = (lambda pb: (pb.alpha_composite(PACK, (10, 10)), pb)[1])(pill(PACK.width + 20, PACK.height + 20, (255, 255, 255, 255), r=26))
    src = os.path.join(ROOT, it['file']); wd = os.path.join(ROOT, 'out', f'work{day:02d}'); os.makedirs(wd, exist_ok=True)
    # 1) cut audio
    fa = ''.join(f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st={e - s - 0.06:.3f}:d=0.06[a{i}];" for i, (s, e) in enumerate(segs))
    fa += ''.join(f'[a{i}]' for i in range(len(segs))) + f'concat=n={len(segs)}:v=0:a=1,aresample=44100,aformat=channel_layouts=stereo,dynaudnorm=f=150:g=15,volume=1.2[a]'
    wav = os.path.join(wd, 'cut.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-filter_complex', fa, '-map', '[a]', wav], check=True)
    total = sum(e - s for s, e in segs)
    # 2) frames
    cap = cv2.VideoCapture(src); sfps = cap.get(cv2.CAP_PROP_FPS) or 30
    tl = []  # output time -> source time
    acc = 0
    for s, e in segs: tl.append((acc, acc + e - s, s)); acc += e - s
    def src_t(t):
        for a0, a1, s in tl:
            if t < a1: return s + (t - a0)
        return tl[-1][2] + (t - tl[-1][0])
    lg = logo_pill(110)
    nm = box(it['farmer'] + (f' • {it["state"]}' if it['state'] and it['state'] not in it['farmer'] else ''), 52, (255, 255, 255), GREEN + (240,), outline=YEL + (255,), r=24)
    chips = [box(p, 42, (20, 20, 20), YEL + (255,), padx=24, pady=8, r=16) for p in it['products']]
    hk = text(it['hook'], 88 if len(it['hook']) < 20 else 76, YEL, 7, (0, 60, 0))
    tag = box('असली किसान • असली नतीजे', 54, (255, 255, 255), RED + (245,), outline=YEL + (255,))
    grad = np.zeros((H, W, 4), np.uint8); yy = np.arange(H)[:, None]
    grad[..., 3] = (np.clip((yy - 1250) / 670, 0, 1) * 200 + np.clip((300 - yy) / 300, 0, 1) * 150).astype(np.uint8).repeat(W, 1)
    GRAD = Image.fromarray(grad, 'RGBA')
    state = {'pos': -1, 'frame': None}
    def get_frame(st):
        fi = int(round(st * sfps))
        if fi != state['pos'] + 1 or state['frame'] is None:
            cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        if fi != state['pos']:
            ok, f = cap.read()
            if ok: state['frame'] = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
            state['pos'] = fi
        return state['frame']
    def g(t):
        f = get_frame(src_t(t)); h, w = f.shape[:2]
        if w / h > 0.7:  # landscape/square source: blurred fill + fit width
            bg = cover_bg(f, dark=0.35); s = W / w; fg = cv2.resize(f, (W, int(h * s)))
            y0 = (H - fg.shape[0]) // 2 - 60; bg[y0:y0 + fg.shape[0]] = fg; c = Image.fromarray(bg).convert('RGBA')
        else:  # portrait: full-screen cover crop with slow push-in
            z = 1.0 + 0.04 * (t / max(total, 1)); s = max(W / w, H / h) * z
            fr = cv2.resize(f, (int(w * s) + 1, int(h * s) + 1), interpolation=cv2.INTER_LINEAR)
            y0 = (fr.shape[0] - H) // 2; x0 = (fr.shape[1] - W) // 2
            c = Image.fromarray(fr[y0:y0 + H, x0:x0 + W]).convert('RGBA')
        c.alpha_composite(GRAD)
        paste(c, lg, 30 + lg.width / 2, 40 + lg.height / 2)
        # hook in first 3 s
        if t < 3.2:
            a = 1 - clamp((t - 2.8) / 0.4)
            slam(c, tag, W / 2, 420, 0.0, t, rot=-2); slam(c, hk, W / 2, 570, 0.3, t, big=2.6)
        # name + products (after hook)
        k = ease_out((t - 0.6) / 0.4)
        paste(c, nm, W / 2, 1660 + (1 - k) * 80, 1, k)
        if chips:
            x = W / 2 - (sum(ch.width for ch in chips) + 14 * (len(chips) - 1)) / 2
            for ch in chips: paste(c, ch, x + ch.width / 2, 1760 + (1 - k) * 80, 1, k); x += ch.width + 14
        paste(c, text('8349990003 | Modernagrigenetics.in', 36, (255, 255, 255), 0, p=POP), W / 2, 1850, 1, k)
        for p0 in packs:
            if p0 <= t < p0 + 3.0:
                k2 = ease_back((t - p0) / 0.45); out_k = clamp((p0 + 3.0 - t) / 0.3)
                paste(c, PACK, W - 230 + (1 - k2) * 500 + (1 - out_k) * 500, 820, 0.78, 1, rot=-6 + 2 * math.sin((t - p0) * 4))
        if kgs is not None:
            for gi, (t0, t1, ws_) in enumerate(kgs):
                if t0 <= t < t1:
                    act = max([j for j, w_ in enumerate(ws_) if w_[0] <= t] or [0])
                    paste(c, kara_img(gi, ws_, act), W / 2, 1420, 1 + 0.06 * max(0, 1 - (t - t0) / 0.12)); break
        # subtitles
        for t0, t1, tx in (subs if kgs is None else []):
            if t0 <= t < t1:
                si = sub_img(tx); paste(c, si, W / 2, 1420, 1 + 0.08 * max(0, 1 - (t - t0) / 0.15)); break
        if t < 0.1: c.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(255 * (1 - t / 0.1)))))
        return c
    mainv = os.path.join(wd, 'cutmain.mp4'); encode_frames(g, int(total * FPS), wav, mainv)
    # 3) short end card
    outro(it, os.path.join(wd, 'c.mp4'), os.path.join(wd, 'c.wav'))
    parts = [mainv]
    if cut.get('promo'): promo_card(it, os.path.join(wd, 'p.mp4'), os.path.join(wd, 'p.wav')); parts.append(os.path.join(wd, 'p.mp4'))
    parts.append(os.path.join(wd, 'c.mp4'))
    lst = os.path.join(wd, 'list2.txt'); open(lst, 'w').write(''.join(f"file '{x}'\n" for x in parts))
    final = os.path.join(ROOT, 'out', f'day{day:02d}.mp4'); tmp = final + '.tmp.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', tmp], check=True)
    os.replace(tmp, final)
    open(os.path.join(ROOT, 'out', f'day{day:02d}_caption.txt'), 'w').write(caption(it))
    return final


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == 'cut': print('done', reel_cut(int(sys.argv[1])))
    else: classic_main()
