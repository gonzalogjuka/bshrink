"""Shrinks photos made here and checks the result with another JPEG library.
Usage: python tests/real.py bshrink.exe [a folder with real photos]     Needs: pip install pillow numpy"""
import ctypes, glob, hashlib, io, os, shutil, subprocess, sys, tempfile, time, winreg
import numpy as np
from PIL import Image, ImageCms, ImageDraw
X = os.path.abspath(sys.argv[1]); ok = True
d = tempfile.mkdtemp(prefix='bshrink ñ '); P = lambda *a: os.path.join(d, *a)
def load(f): return Image.open(io.BytesIO(open(f, "rb").read()))  # no file stays open: Windows could not delete it
def run(*a, cwd=None):
    r = subprocess.run([X, *a], capture_output=True, text=True, encoding='utf8', timeout=100, cwd=cwd, input='\n'); return r.returncode, r.stdout + r.stderr
PLACES = ['Directory'] + ['SystemFileAssociations\\' + e for e in ('.jpg', '.jpeg', '.jpe', '.jfif')]
def menu(name, sub=''):
    out = []
    for place in PLACES:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Software\\Classes\\%s\\shell\\bshrink%s' % (place, sub)) as k: out.append(winreg.QueryValueEx(k, name)[0])
        except FileNotFoundError: out.append(None)
    return out
def shell(target):  # what a click does, in a minimized window that does not take the focus. Returns its process.
    class Info(ctypes.Structure): _fields_ = [('size', ctypes.c_uint32), ('mask', ctypes.c_uint32), ('window', ctypes.c_void_p)] + [(n, ctypes.c_wchar_p) for n in ('verb', 'file', 'args', 'dir')] + [('show', ctypes.c_int)] + [(n, ctypes.c_void_p) for n in ('inst', 'list', 'cls', 'key')] + [('hot', ctypes.c_uint32), ('icon', ctypes.c_void_p), ('process', ctypes.c_void_p)]
    i = Info(size=ctypes.sizeof(Info), mask=0x440, verb='bshrink', file=target, show=7)
    return i.process if ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(i)) else None
def end(process):
    k = ctypes.windll.kernel32; h = ctypes.c_void_p(process); alive = k.WaitForSingleObject(h, 300) == 258; k.TerminateProcess(h, 9); k.WaitForSingleObject(h, 5000); k.CloseHandle(h); return alive
def appears(f):
    for _ in range(100):
        if os.path.exists(f): return True
        time.sleep(.1)
def chk(name, c, extra=''):
    global ok; ok &= bool(c); print('OK ' if c else 'BAD', name, '' if c else '\n' + str(extra))
def psnr(a, b):
    e = ((np.asarray(a.convert('RGB'), float) - np.asarray(b.convert('RGB'), float)) ** 2).mean(); return 99 if e == 0 else 10 * np.log10(65025 / e)
def scene(w, h, seed=1):
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w]
    a = np.stack([120 + 80 * np.sin(x / 90 + i) + 40 * np.cos(y / 70 - i) for i in range(3)], -1) + rng.normal(0, 4, (h, w, 3))
    im = Image.fromarray(a.clip(0, 255).astype('uint8')); g = ImageDraw.Draw(im)
    for i in range(12): g.ellipse([i * w // 12, h // 3, i * w // 12 + w // 15, h // 2], fill=(20 * i, 255 - 20 * i, 90))
    return im
def tree(p): return {os.path.relpath(f, p): (hashlib.sha256(open(f, 'rb').read()).hexdigest(), os.stat(f).st_mtime_ns) for f in glob.glob(glob.escape(p) + '/**/*', recursive=True) if os.path.isfile(f)}
before_menu = (menu('', '\\command')[0], menu('MUIVerb')[0])  # to leave the menu as it was
try:
    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    ex = Image.Exif(); ex[274] = 6; ex[271] = 'Camera'; ex[306] = '2019:03:04 05:06:07'; ex.get_ifd(0x8769)[36867] = '2019:03:04 05:06:07'; ex.get_ifd(0x8825)[1] = 'S'; ex.get_ifd(0x8825)[2] = (34.0, 36.0, 12.0)
    t = P('Trip 2019', 'día 1', 'é'); os.makedirs(t); big = scene(3000, 2000)
    big.save(t + '/rotated.jpg', quality=96, exif=ex, icc_profile=icc, comment=b'hello')
    T = lambda n: P('Trip 2019', n)
    big.convert('L').save(T('gray.JPG'), quality=95); scene(700, 500).convert('CMYK').save(T('print.jpg'), quality=97)
    big.save(T('progressive.jpeg'), quality=96, progressive=True); scene(1201, 801).save(T('odd 😀.jpg'), quality=97, subsampling=0)
    big.save(T('small already.jpg'), quality=60); scene(1, 1).save(T('dot.jpg')); scene(17, 900).save(T('thin.jpg'), quality=98)
    whole = open(T('progressive.jpeg'), 'rb').read(); open(T('cut.jpg'), 'wb').write(whole[:300]); open(T('text.jpg'), 'w').write('not a photo'); open(T('empty.jpg'), 'w').close()
    open(T('video.mp4'), 'wb').write(b'x'); open(T('phone.heic'), 'wb').write(b'x'); scene(50, 50).save(T('shot.png'))
    deep = T('x' * 100) + '\\' + 'y' * 100 + '\\' + 'z' * 60; os.makedirs('\\\\?\\' + deep); scene(900, 600).save('\\\\?\\' + deep + '\\far.jpg', quality=97)
    for f in glob.glob(glob.escape(P('Trip 2019')) + '/**/*.*', recursive=True): os.utime(f, (1551675967, 1551675967))
    before = tree(P('Trip 2019')); t0 = time.perf_counter(); c, o = run(P('Trip 2019')); print('   %.1f s\n%s' % (time.perf_counter() - t0, o))
    S = P('Trip 2019 (small)'); s = lambda *n: os.path.join(S, *n)
    chk('damaged photos are reported, the rest go on', c == 1 and all(n in o for n in ('cut.jpg', 'text.jpg', 'empty.jpg')) and o.count('Could not') == 3, o)
    chk('says what it left out', '1 .heic' in o and '1 .mp4' in o and '1 .png' in o, o)
    chk('originals untouched', before == tree(P('Trip 2019')))
    chk('no drafts are left', not glob.glob(glob.escape(S) + '/**/*.part', recursive=True))
    whole_copy = lambda n: open(T(n), 'rb').read() == open(s(n), 'rb').read() and int(os.stat(s(n)).st_mtime) == 1551675967
    chk('damaged photos are copied, so none is missing', all(map(whole_copy, ('cut.jpg', 'text.jpg', 'empty.jpg'))) and '3 photos copied as is: could not' in o, o)
    c, o = run(T('text.jpg')); chk('but not when it is the only one', c == 1 and 'Could not shrink' in o and not os.path.exists(T('text (small).jpg')), o)
    whole = bytearray(open(T('small already.jpg'), 'rb').read()); k = whole.index(b'\xff\xda'); whole[k + 12] = 0; os.mkdir(P('samsung')); open(P('samsung', 'focus.jpg'), 'wb').write(whole)
    c, o = run(P('samsung'), '--quality', '30'); chk('photos of some Samsung phones', c == 0 and '1 photo:' in o and psnr(Image.open(T('small already.jpg')), Image.open(P('samsung (small)', 'focus.jpg'))) > 33, o)
    a, b = load(t + '/rotated.jpg'), load(s('día 1', 'é', 'rotated.jpg'))
    chk('same date, place, rotation and camera', a.info['exif'] == b.info['exif'] and b.getexif()[274] == 6)
    chk('same color profile and comment', b.info['icc_profile'] == icc and b.info['comment'] == b'hello')
    chk('same date on disk', int(os.stat(s('día 1', 'é', 'rotated.jpg')).st_mtime) == 1551675967)
    for n in ('día 1/é/rotated.jpg', 'gray.JPG', 'progressive.jpeg', 'odd 😀.jpg', 'thin.jpg'):
        i, j = P('Trip 2019', n), s(n); q = psnr(load(i), load(j)); r = os.path.getsize(j) / os.path.getsize(i)
        chk('looks the same: %s (%.1f dB, %.0f%%)' % (n, q, r * 100), q > 33 and r < .9 and load(i).size == load(j).size, (q, r))
    same = lambda n: open(T(n), 'rb').read() == open(s(n), 'rb').read()
    chk('copied as is: already small, print colors', same('small already.jpg') and same('print.jpg'))
    chk('one pixel', load(s('dot.jpg')).size == (1, 1))
    chk('very long path', os.path.exists('\\\\?\\' + deep.replace('Trip 2019', 'Trip 2019 (small)') + '\\far.jpg'))
    os.remove(s('gray.JPG')); mark = tree(S); c, o = run(P('Trip 2019')); now = tree(S)
    chk('run again: only does what is missing', 'gray.JPG' in now and all(now[k] == v for k, v in mark.items()) and 'already there' in o, o)
    c, o = run(P('Trip 2019', 'progressive.jpeg'), '--max', '1000', '--quality', '92'); j = load(T('progressive (small).jpeg'))
    chk('one photo, with --max', c == 0 and j.size == (1000, 667) and psnr(big.resize((1000, 667), Image.LANCZOS), j) > 33, o)
    c, o = run('.', '--out', P('other place'), cwd=t); chk('current folder and --out', c == 0 and os.path.exists(P('other place', 'rotated.jpg')), o)
    c, o = run(P('Trip 2019'), '--out', T('in')); chk('refuses to write inside the source', c == 2 and not os.path.exists(T('in')), o)
    c, o = run(T('shot.png')); chk('not a JPEG', c == 2 and 'not a JPEG' in o, o)
    c, o = run(P('nope')); chk('missing folder', c == 2 and 'does not exist' in o, o)
    os.mkdir(P('none')); c, o = run(P('none')); chk('folder without photos', c == 2 and not os.path.exists(P('none (small)')), o)
    # The right-click menu, run by Windows itself.
    c, o = run('menu', 'on', 'Achicar ñ'); chk('menu on', c == 0 and menu('MUIVerb') == ['Achicar ñ'] * 5 and menu('', '\\command') == ['"%s" ask "%%1"' % X] * 5, o)
    os.mkdir(P('día 2')); shutil.copy(T('gray.JPG'), P('día 2', 'a b.jpg')); shutil.copy(T('gray.JPG'), P('día 2', 'c.JPEG'))
    for target, result in ((P('día 2', 'a b.jpg'), P('día 2', 'a b (small).jpg')), (P('día 2', 'c.JPEG'), P('día 2', 'c (small).JPEG')), (P('día 2'), P('día 2 (small)', 'c.JPEG'))):
        p = shell(target); chk('Windows runs it on ' + os.path.basename(target), p and appears(result)); chk('and the window waits', p and end(p))
    c, o = run('ask', P('nope')); chk('ask explains errors', c == 2 and 'does not exist' in o and 'Press Enter' in o, o)
    c, o = run('menu', 'off'); chk('menu off leaves nothing', c == 0 and menu('MUIVerb') == [None] * 5, o)
    c, o = run('menu', 'off'); chk('menu off twice', c == 0 and 'was not' in o, o)
    if len(sys.argv) > 2:
        out = P('real'); t0 = time.perf_counter(); c, o = run(sys.argv[2], '--out', out); print('   %.1f s\n%s' % (time.perf_counter() - t0, o))
        for f in sorted(os.listdir(out)):
            a, b = load(os.path.join(sys.argv[2], f)), load(os.path.join(out, f)); q = psnr(a, b)
            chk('real photo %s %s %.1f dB' % (f, a.size, q), q > 33 and a.info.get('exif') == b.info.get('exif') and a.info.get('icc_profile') == b.info.get('icc_profile'))
finally:
    if before_menu[0]: subprocess.run([before_menu[0].split('"')[1], 'menu', 'on', before_menu[1]], capture_output=True)
    elif any(menu('MUIVerb')): run('menu', 'off')
    shutil.rmtree('\\\\?\\' + d)
sys.exit(0 if ok else 1)
