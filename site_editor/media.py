"""Photos, pictures, videos and the CV: everything that arrives as an uploaded (or dropped) file."""
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime

from . import config, content
from .config import UserError

FFMPEG = '/usr/bin/ffmpeg' if os.path.exists('/usr/bin/ffmpeg') else shutil.which('ffmpeg')
FFPROBE = '/usr/bin/ffprobe' if os.path.exists('/usr/bin/ffprobe') else shutil.which('ffprobe')


def capabilities():
    """What this computer can do, so the editor page can explain what is missing."""
    try:
        import PIL  # noqa: F401
        pictures = True
    except ImportError:
        pictures = False
    return {'pictures': pictures, 'video': bool(FFMPEG and FFPROBE)}


def stamp():
    return datetime.now().strftime('%Y%m%d-%H%M%S')


def safe_slug(text):
    return re.sub(r'[^a-z0-9]+', '-', (text or 'file').lower()).strip('-')[:30] or 'file'


def open_picture(tmp):
    try:
        from PIL import Image, ImageOps
    except ImportError:
        raise UserError('Pictures need the "Pillow" package, which is not installed. Run this, then start the '
                        'editor again:   "%s" -m pip install Pillow' % sys.executable)
    try:
        with Image.open(tmp) as original:   # closed here: Windows cannot delete a file that is still open
            return ImageOps.exif_transpose(original).convert('RGB'), Image
    except Exception:
        raise UserError('That file is not a picture the editor can read. Use a JPG or PNG picture.')


# ---------------------------------------------------------------- pictures

def save_photo(tmp):
    repo = config.repo()
    im, Image = open_picture(tmp)
    side = min(im.size)
    left, top = (im.width - side) // 2, max(0, (im.height - side) // 3)
    square = im.crop((left, top, left + side, top + side))
    rel = config.UPLOADS / ('photo-%s.jpg' % stamp())
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    square.resize((480, 480), Image.LANCZOS).save(repo / rel, quality=88)
    # The browser-tab icon is a tighter crop of the same photo.
    face = square.crop((side // 6, side // 8, side * 5 // 6, side * 19 // 24))
    face.resize((180, 180), Image.LANCZOS).save(repo / 'assets' / 'icon-180.png', optimize=True)
    face.resize((48, 48), Image.LANCZOS).save(repo / 'assets' / 'icon-48.png', optimize=True)
    return {'path': rel.as_posix()}


def save_paper_image(tmp, pub):
    repo = config.repo()
    im, Image = open_picture(tmp)
    target = 16 / 9
    if im.width / im.height > target:
        w = int(im.height * target)
        im = im.crop(((im.width - w) // 2, 0, (im.width - w) // 2 + w, im.height))
    else:
        h = int(im.width / target)
        im = im.crop((0, (im.height - h) // 2, im.width, (im.height - h) // 2 + h))
    rel = config.UPLOADS / ('%s-%s.jpg' % (safe_slug(pub), stamp()))
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    im.resize((640, 360), Image.LANCZOS).save(repo / rel, quality=88)
    return {'path': rel.as_posix()}


# ---------------------------------------------------------------- CV

def save_cv(tmp):
    repo = config.repo()
    with open(tmp, 'rb') as f:
        if f.read(5) != b'%PDF-':
            raise UserError('That file is not a PDF. Export your CV as a PDF and upload that.')
    name = content.cv_file(content.load_site())
    shutil.copyfile(tmp, repo / name)
    return {'path': name, 'size_kb': (repo / name).stat().st_size // 1024}


def cv_info():
    name = content.cv_file(content.load_site())
    f = config.repo() / name
    if not f.exists():
        return {'exists': False, 'path': name, 'size_kb': 0, 'modified': ''}
    return {'exists': True, 'path': name, 'size_kb': f.stat().st_size // 1024,
            'modified': datetime.fromtimestamp(f.stat().st_mtime).strftime('%d %B %Y')}


# ---------------------------------------------------------------- video

def run_ffmpeg(args, what):
    if not FFMPEG:
        raise UserError('Video tools (ffmpeg) are not installed on this computer, so %s is not possible. '
                        'Install ffmpeg, or use a picture instead.' % what)
    r = subprocess.run([FFMPEG, '-y', '-v', 'error', *args], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=3600)
    if r.returncode != 0:
        raise UserError('The video could not be processed. Try another file (MP4 works best).', r.stderr[-2000:])


def probe(path):
    if not FFPROBE:
        return {}
    r = subprocess.run([FFPROBE, '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=codec_name:format=duration', '-of', 'json', str(path)],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
    try:
        info = json.loads(r.stdout)
        return {'codec': (info.get('streams') or [{}])[0].get('codec_name'),
                'duration': float(info.get('format', {}).get('duration', 0))}
    except Exception:
        return {}


def mmss(seconds):
    seconds = int(round(seconds or 0))
    return '%d:%02d' % (seconds // 60, seconds % 60)


def make_clip(video_rel, pub, start):
    """Cut the 4-second silent loop shown next to a paper, plus its still picture."""
    repo = config.repo()
    video = (repo / video_rel).resolve()
    if repo not in video.parents or not video.exists():
        raise UserError('The full video for this paper was not found.')
    start = max(0.0, float(start or 0))
    info = probe(video)
    if info.get('duration') and start > info['duration'] - 1:
        raise UserError('The video is only %s long, so the clip cannot start at second %g.' % (mmss(info['duration']), start))
    name = '%s-clip-%s' % (safe_slug(pub), stamp())
    clip_rel, poster_rel = config.UPLOADS / (name + '.mp4'), config.UPLOADS / (name + '.jpg')
    (repo / clip_rel).parent.mkdir(parents=True, exist_ok=True)
    vf = 'scale=640:360:force_original_aspect_ratio=increase,crop=640:360,fps=24'
    run_ffmpeg(['-ss', str(start), '-t', '4', '-i', str(video), '-an', '-vf', vf, '-c:v', 'libx264', '-profile:v', 'high',
                '-pix_fmt', 'yuv420p', '-crf', '30', '-preset', 'slow', '-movflags', '+faststart', str(repo / clip_rel)],
               'making the short clip')
    run_ffmpeg(['-i', str(repo / clip_rel), '-frames:v', '1', '-q:v', '4', str(repo / poster_rel)], 'making the preview picture')
    return {'clip': clip_rel.as_posix(), 'poster': poster_rel.as_posix(), 'duration': mmss(info.get('duration'))}


def save_paper_video(tmp, original_name, pub, start):
    repo = config.repo()
    if not (FFMPEG and FFPROBE):
        raise UserError('Video tools (ffmpeg) are not installed on this computer, so videos cannot be added yet. '
                        'Install ffmpeg, or use a picture instead.')
    info = probe(tmp)
    if not info.get('duration'):
        raise UserError('That file is not a video the editor can read. MP4 or MOV files work best.')
    rel = config.VIDEOS / ('%s-%s.mp4' % (safe_slug(pub), stamp()))
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    size = os.path.getsize(tmp)
    if original_name.lower().endswith('.mp4') and info.get('codec') == 'h264' and size <= config.GITHUB_SAFE_BYTES:
        shutil.copyfile(tmp, repo / rel)
    else:
        # Convert to a web-friendly MP4 that fits under GitHub's size limit.
        for crf, width in ((24, 1920), (28, 1280), (32, 960), (36, 854)):
            run_ffmpeg(['-i', str(tmp), '-vf', "scale='min(%d,iw)':-2" % width, '-c:v', 'libx264', '-crf', str(crf),
                        '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '96k',
                        '-movflags', '+faststart', str(repo / rel)], 'converting the video')
            if (repo / rel).stat().st_size <= config.GITHUB_SAFE_BYTES:
                break
        else:
            (repo / rel).unlink(missing_ok=True)
            raise UserError('This video is too long to fit under GitHub\'s 100 MB limit. Upload a shorter cut.')
    if start is None or start == '':
        start = min(10.0, info['duration'] * 0.1)
    out = make_clip(rel.as_posix(), pub, start)
    out['full_video'] = rel.as_posix()
    out['converted'] = not (repo / rel).stat().st_size == size
    return out


def save_upload(kind, tmp, q):
    """Route one uploaded file to the right handler."""
    with config.LOCK:
        if kind == 'photo':
            return save_photo(tmp)
        if kind == 'cv':
            return save_cv(tmp)
        if kind == 'paper-image':
            return save_paper_image(tmp, q.get('pub', 'paper'))
        if kind == 'paper-video':
            return save_paper_video(tmp, q.get('filename', ''), q.get('pub', 'paper'), q.get('start'))
    raise UserError('Unknown kind of upload.')
