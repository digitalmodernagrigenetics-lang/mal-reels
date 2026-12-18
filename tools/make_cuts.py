"""Build cuts.json entry (segments + Hindi subtitles) from an ElevenLabs Scribe word list.
Usage: python3 tools/make_cuts.py <day> <words.json> "s1-e1,s2-e2,..."
words.json = the `words` list of the transcript (each {text,type,start,end}).
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = {'Sheriff': 'शेरिफ', 'demonstration': 'डेमो', 'demo': 'डेमो', 'result': 'रिज़ल्ट', 'Result': 'रिज़ल्ट', 'Shining': 'शाइनिंग',
       'shining': 'शाइनिंग', 'growth': 'ग्रोथ', 'plant': 'पौधे', 'type': 'टाइप', 'try': 'ट्राई', 'Plus': 'प्लस', 'November': 'नवंबर',
       'October': 'अक्टूबर', 'December': 'दिसंबर', 'September': 'सितंबर', 'Super': 'सुपर', 'Top': 'टॉप', 'Stick': 'स्टिक',
       'Black': 'ब्लैक', 'Magic': 'मैजिक', 'Mexico': 'मेक्सिको', 'spray': 'स्प्रे', 'acre': 'एकड़'}

def main(day, words_path, spec):
    ws = [w for w in json.load(open(words_path)) if w.get('type', 'word') == 'word']
    segs = [[float(a), float(b)] for a, b in (p.split('-') for p in spec.split(','))]
    subs, acc = [], 0.0
    for s, e in segs:
        seg = [w for w in ws if w['start'] >= s - 0.05 and w['end'] <= e + 0.1]
        chunk = []
        def flush():
            if chunk:
                txt = ' '.join(c['t'] for c in chunk if c['t'])
                if txt: subs.append([round(max(acc, chunk[0]['start'] - s + acc), 2), round(chunk[-1]['end'] - s + acc + 0.15, 2), txt])
            chunk.clear()
        for w in seg:
            t = w['text'].rstrip('।,?.!-'); end = w['text'][-1:] in '।?!'
            chunk.append({'t': REP.get(t, t), 'start': w['start'], 'end': w['end']})
            if end or len(chunk) >= 5: flush()
        flush(); acc += e - s
    for i in range(len(subs) - 1):
        if subs[i + 1][0] - subs[i][1] < 0.5: subs[i][1] = subs[i + 1][0]
    out = []
    for x in subs:
        if out and (len(x[2].split()) <= 1 or x[1] - x[0] < 0.6) and len(out[-1][2].split()) + len(x[2].split()) <= 7:
            out[-1][2] += ' ' + x[2]; out[-1][1] = x[1]
        else: out.append(x)
    p = os.path.join(ROOT, 'cuts.json'); c = json.load(open(p)) if os.path.exists(p) else {}
    c[str(day)] = {'segments': segs, 'subs': out}
    json.dump(c, open(p, 'w'), ensure_ascii=False, indent=1)
    print(f'day {day}: {len(segs)} segments, {acc:.1f}s, {len(out)} subtitles')

if __name__ == '__main__': main(int(sys.argv[1]), sys.argv[2], sys.argv[3])
