"""Build all art/signs textures from scratch and write report.json.
Run:  python make.py
Reads tr/ui.json at run time for every label wording."""
import sys, os, json, traceback, importlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import *

MAP = {
    # EVENT
    'BS004_7': 'bs004_7', 'BS094_1': 'bs094_1', 'E001_53': 'e001_53', 'F000_27': 'f000_27', 'F000_28': 'f000_28',
    'F000_29': 'f000_29', 'F000_31': 'f000_31', 'F001_3': 'f001_3', 'F002_2': 'f002_2', 'F011_9': 'f011_9',
    'F013_3': 'f013_3', 'F015_7': 'f015_7', 'F030_2': 'f030_2', 'F042_6': 'f042_6', 'F042_25': 'f042_25',
    'F042_26': 'f042_26', 'F046_2': 'f046_2', 'F053_1': 'f053_1', 'F077_4': 'f077_4', 'F077_5': 'f0_zoom5',
    'F077_6': 'f0_zoom6', 'F078_7': 'f0_zoom78', 'F079_7': 'f0_zoom79', 'F080_5': 'f0_zoom80', 'F081_8': 'f081_8',
    'F094_3': 'f094_3', 'F094_4': 'f094_4', 'N013_4': 'n013_4', 'N013_11': 'n013_11', 'S002_9': 's002_9', 'S009_7': 's009_7',
    # IM
    'IM057601': 'im057601', 'IM059801': 'im059801', 'IM059802': 'im059802', 'IM059803': 'im059803', 'IM060501': 'im060501',
    # MAPSIGN
    'MANSION_82': 'mansion_82', 'MAPOBJ01_198': 'mapobj01_198', 'MAPOBJ01_315': 'mapobj01_315', 'MAPOBJ01_340': 'mapobj01_340',
    'MAPOBJ10_265': 'mapobj10_265', 'MAPOBJ23_302': 'mapobj23_302', 'X_23_39': 'x_23_39', 'X_11_19': 'x_11_19',
    'X_14_14': 'x_14_14', 'X_15_17': 'x_15_17', 'X_21_17': 'x_21_17', 'X_21_22': 'x_21_22', 'X_21_24': 'x_21_24',
    'X_23_21': 'x_23_21', 'X_40_28': 'x_40_28', 'MANSION_91': 'mansion_91', 'MANSION_93': 'mansion_93', 'MANSION_99': 'mansion_99',
    'MANSION_107': 'mansion_107', 'MANSION_106': 'mansion_106', 'MAPOBJ01_296': 'mapobj01_296', 'MANSION_96': 'mansion_96',
    # EYECAT
    'EYECAT_3': 'eyecat_3', 'EYECAT_4': 'eyecat_4', 'EYECAT_5': 'eyecat_5', 'EYECAT_6': 'eyecat_6',
}
SKIP_REASON = {
    'F077_7': 'all listed captions illegible at native resolution (ui.json en empty); console screens left unchanged',
    'N008_5': 'all listed captions illegible (ui.json en empty); small map labels left unchanged',
    'N011_10': 'all listed captions illegible (ui.json en empty); chalkboard handwriting left unchanged',
    'MAPOBJ10_267': 'all listed documents illegible (ui.json en empty); left unchanged',
    'X_19_32': 'all listed slips/envelopes illegible (ui.json en empty); left unchanged',
}
MODULES = ['p_magi', 'p_im', 'p_event', 'p_maps', 'p_eye']

def js(o):
    import numpy as np
    if isinstance(o, dict): return {str(k): js(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [js(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    if isinstance(o, np.bool_): return bool(o)
    return o

def main(only=None):
    fns = {}
    for mname in MODULES:
        m = importlib.import_module(mname)
        for name in dir(m):
            if callable(getattr(m, name)) and not name.startswith('_') and getattr(getattr(m, name), '__module__', '') == mname:
                fns[name] = getattr(m, name)
    report = []
    for id in IDS:
        x = INV[id]
        if id in SKIP_REASON:
            report.append(dict(id=id, where='whole texture', en_used='', cap=None, sx=None, status='skipped (illegible)',
                               remark=SKIP_REASON[id]))
            continue
        fn = MAP.get(id)
        if fn is None or fn not in fns:
            report.append(dict(id=id, where='whole texture', en_used='', cap=None, sx=None, status='FAILED', remark='no renderer'))
            continue
        if only and id not in only: continue
        try:
            a, info = fns[fn]()
            if a is None:
                for it in (info if isinstance(info, list) else [info]):
                    report.append(dict(id=id, where=it.get('where', 'whole texture'), en_used='', cap=None, sx=None,
                                       status='left unchanged', remark=it.get('status', '') + ': 64x64 note (about 56x40 px above the German line) cannot hold two sentences legibly; tried 4-6 px hand text, unreadable/overlapping'))
                continue
            requant = bool(getattr(a, 'requant', False))
            err = a.save(requant=requant)
            items = info if isinstance(info, list) else [info]
            for it in items:
                if not isinstance(it, dict):
                    it = dict(en=str(it))
                used = it.get('used') or it.get('en') or ''
                st = it.get('status') or 'done'
                remark_parts = []
                if it.get('where'): remark_parts.append('where=' + str(it['where']))
                if err is not None and isinstance(err, (int, float)) and err > 3: remark_parts.append('palette_err=%.1f' % err)
                if requant: remark_parts.append('requantized palette')
                if it.get('using_short'): remark_parts.append('short form used')
                if it.get('note'): remark_parts.append(str(it['note']))
                report.append(dict(id=id, where=it.get('where', 'whole texture'), en_used=used, cap=it.get('cap'), sx=it.get('sx'),
                                   status=st, remark='; '.join(remark_parts)))
            print('%-14s OK  err=%s  %s' % (id, err, fn))
        except Exception as e:
            traceback.print_exc()
            report.append(dict(id=id, where='whole texture', en_used='', cap=None, sx=None, status='FAILED', remark=repr(e)))
            print('%-14s FAILED %r' % (id, e))
    if not only:
        # custom notes
        notes = {
            'MANSION_82': 'All chart cells (title, 7 day headers, 5 row labels, 35 day cells with S/M/A inside kept hearts/circles) and 7 calendar weekday headers replaced. Row labels Breakfast/Clean Bath/Laundry use two lines to fit the 25 px label column.',
            'X_21_17': 'Stored sideways-timetable: heading Timetable is rotated 90 deg (reads top to bottom) like the original vertical heading; 29 subject cells replaced with the short codes (M, J, HE, PE, E, Sc, SS, Mu, A, C) because cells are only 8x8 px; bottom labels M T W Th F placed under columns 1-5. Column 6 label (土, Sat) has NO entry in ui.json so it was left as the original kanji - needs a translator entry (e.g. "S").',
            'MANSION_93': 'Mandarin Wine box already reads MANDARIN WINE in the original texture, left untouched. Some dark low-contrast text (HI-CASHI logo, UCC coffee pack) left as original.',
            'X_21_22': 'To make Fire Hydrant legible the illegible beige notice paper and tiny cabinet instruction print on the red front (both listed illegible in ui.json) were replaced by the red panel and the legible 2-line label.',
            'X_11_19': 'Existing small NO ENTRY (duplicate) erased per rule 5; red header re-lettered NO ENTRY and black text re-flowed as Authorized / Personnel / Only.',
            'F013_3': 'Banner re-lettered; 4 sake-barrel labels re-lettered with wrapped words (Congrat-/ulations/on J.A. and Congrat-/ulations/on the/Unveiling) at cap 8.4 px because each label is only ~34x63 px; tiny side columns (illegible) painted out to fit. Barrel 4 is cut at the right edge like the original.',
            'F042_26': 'VOTE title and stamp APPROVED; stamp text cap 17.8 px (narrow condensed) to fit the 66 px box cut at the right edge.',
            'F077_4': 'VOTE title and stamp REJECTED; stamp text cap 17 px to fit the 66 px box cut at the right edge.',
            'F081_8': 'Same MAGI screen as F042_26 with red polygons; VOTE + APPROVED identical placement.',
            'F077_5': 'VOTE title rendered at the zoomed scale/offset (x1.98) matched from the BALTHASAR-2 polygon; only the cropped left fragment of V is visible at the right edge, like the original cropped kanji.',
            'F077_6': 'Same zoomed VOTE transform as F077_5/F078_7/F079_7/F080_5.',
            'F078_7': 'Same zoomed VOTE transform as F077_5.',
            'F079_7': 'Same zoomed VOTE transform as F077_5.',
            'F080_5': 'Same zoomed VOTE transform as F077_5.',
            'F015_7': 'Capacity 10 fits at cap 8.0 px (narrow bold) on the small 46x9 px plaque.',
            'EYECAT_3': '7 legible captions replaced on the sepia collage; Operations Plan thumbnail re-lettered along its tilt and underline redrawn; all illegible captions left.',
            'EYECAT_4': '3 legible captions replaced (upper middle used 3 short lines, upper right 2 lines, MAGI line glowing cyan); clipped left caption and lower-right dim caption left as original (illegible).',
            'EYECAT_5': '5 legible captions replaced; DENIED rotated 28 deg at the right edge and cropped like the original 否定.',
            'EYECAT_6': '4 legible captions replaced; Attack centred on the black tile; fine captions left as original (illegible).',
            'S009_7': 'Transparent-background NERV card: white Special Agency + large NERV (emphasised) centred; transparent background kept.',
            'S002_9': 'Only the cropped lower strokes of the top row (安全第一) replaced by the clipped bottom of SAFETY FIRST at the top edge; existing English SAFETY FIRST beneath preserved.',
            'F094_4': 'Upper/lower handwriting replaced by 4 lines of Segoe Print Bold warped to the note perspective; existing German Eintritt Verboten! preserved.',
            'F001_3': 'Three handwriting lines replaced with thick marker-style Segoe Print Bold warped to the paper perspective; existing English sign at top preserved.',
            'E001_53': 'Blurred sepia/white agreement: AGREEMENT heading cropped at top like original 契約書, 5 blurred signature names replace the Japanese names, red seals preserved.',
            'F053_1': 'Sepia grade of the same agreement photo (shared geometry with E001_53); blurred to match.',
            'BS004_7': 'Smooth paper gradient rebuilt by 2D polynomial fit; Operations Plan / Outline of EP2 Salvage Procedures / (Including LP3 Supplementary Procedures) re-lettered along the original tilt; TOP SECRET stamp and silhouette preserved.',
            'F002_2': 'Slogan, red brand Wangoro Movers (black shadow), Wan-Go-Ro-Go-Ro and Toll-Free replaced; pink English arc, cat, phone icon and number kept.',
            'F042_6': 'Monitor 3/4 white captions and Kojiri Pass SS replaced (Kojiri Pass SS is cropped at the right edge as in the original); illegible labels left.',
            'F094_3': 'Shin-chan\'s / Room in bold handwritten style on the heart plaque, pink rim and stickers preserved.',
            'F030_2': 'Chalkboard question re-lettered in dark green serif along the original rising baseline.',
            'MANSION_96': 'Geography rendered rotated 90 deg (top to bottom) inside the narrow title column of the sideways textbook; blue grid artwork kept.',
            'MAPOBJ23_302': '128x128 poster: requantized palette so small 8-10 px text is legible. "朝○時より" and "○～○時まで" have en="" in ui.json so left as original; orange poster and logos untouched.',
            'X_23_39': 'Same poster as MAPOBJ23_302 (identical 128x128 image, buffer copy), rendered identically.',
        }
        for r in report:
            if r['id'] in notes and r['status'] not in ('skipped (illegible)',):
                r['remark'] = (r['remark'] + ' | ' if r['remark'] else '') + notes[r['id']]
    json.dump(js(report), open(os.path.join(HERE, 'report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('report entries', len(report))
    return report

if __name__ == '__main__':
    only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    main(only)
