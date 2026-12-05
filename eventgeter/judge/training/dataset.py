"""Dataset configuration of Judge training and extraction.

Without a configuration file the dataset is HumanML3D, the one the paper's Judge is trained on, resolved against the
release paths (eventgeter.paths). A JSON configuration (schema judge-dataset-cfg-v1) describes another dataset; the
FrankenMotion annotation-substitution experiment writes one for FrankenStein
(examples/frankenstein/judge_config.py). Keys (relative paths resolve against the file's directory):
  name / motion_dir / splits{train,val,test} / mirror / mirror_prefix / skip_missing / min_joints
  parser_export / posture_split            parser output of the dataset's captions and its posture split
  expect{train,val}                        optional count assertions of the motion dictionaries
  artifacts{action_dic, mask_file, norm, dir_frames}   vocabulary, mask table, 141-D statistics, direction frames
  vocab{...}                               vocabulary rules (examples/frankenstein/judge_vocab.py)
Mirror policies: files = mirrored motion files <prefix><id>.npy on disk (HumanML3D); feature = the mirror of a train
sample is its 141-D feature mirrored with feat141.mirror_141d and it copies the sample's labels; none = no mirroring.
Mirrors are added to train only."""
import hashlib
import json
from pathlib import Path

from eventgeter import paths

SCHEMA = 'judge-dataset-cfg-v1'
MIRRORS = ('files', 'feature', 'none')
_PATH_KEYS = ('motion_dir', 'parser_export', 'posture_split')


def _abs(base, p):
    if p is None:
        return None
    q = Path(p)
    return q if q.is_absolute() else (base / q).resolve()


def _humanml3d():
    d = paths.data_root()
    return {'name': 'humanml3d', 'motion_dir': paths.motion16_dir(),
            'splits': {s: d / 'splits' / f'{s}_motion_ids.txt' for s in ('train', 'val', 'test')},
            'mirror': 'files', 'mirror_prefix': 'M', 'skip_missing': True, 'min_joints': 22,
            'expect': {'train': 17531, 'val': 2063, 'walk_pos': [7978, 690], 'stage1_pairs': 67378},
            'artifacts': {'dir_frames': d / 'judge_train' / 'dir_frames_v1.pkl'}, '_path': 'humanml3d'}


def load(path=None):
    """None = HumanML3D. Otherwise read and validate a JSON configuration; paths become absolute; the dict also holds
    _path and _sha256."""
    if path is None:
        return _humanml3d()
    p = Path(path).resolve()
    raw = p.read_bytes()
    c = json.loads(raw)
    if c.get('schema') != SCHEMA:
        raise ValueError(f'{p}: schema must be {SCHEMA}, got {c.get("schema")!r}')
    for k in ('name', 'motion_dir', 'splits', 'mirror', 'artifacts'):
        if k not in c:
            raise ValueError(f'{p}: missing {k}')
    if c['mirror'] not in MIRRORS:
        raise ValueError(f'{p}: mirror must be one of {MIRRORS}, got {c["mirror"]!r}')
    if set(c['splits']) != {'train', 'val', 'test'}:
        raise ValueError(f'{p}: splits must be exactly train / val / test')
    if c['name'] == 'humanml3d':
        raise ValueError(f'{p}: the name humanml3d is reserved for the built-in configuration')
    base = p.parent
    for k in _PATH_KEYS:
        if k in c:
            c[k] = _abs(base, c[k])
    c['splits'] = {s: _abs(base, f) for s, f in c['splits'].items()}
    c['artifacts'] = {k: _abs(base, v) for k, v in c['artifacts'].items()}
    c.setdefault('mirror_prefix', 'M')
    c.setdefault('skip_missing', False)
    c.setdefault('min_joints', 22)
    c['_path'] = str(p)
    c['_sha256'] = hashlib.sha256(raw).hexdigest()
    return c


def is_default(cfg=None):
    return (cfg or active())['name'] == 'humanml3d'


_ACTIVE = {'cfg': None}


def use(path=None):
    """Set the current dataset (each entry point calls this once after parsing its arguments); returns the configuration."""
    _ACTIVE['cfg'] = load(path)
    return _ACTIVE['cfg']


def active():
    if _ACTIVE['cfg'] is None:
        _ACTIVE['cfg'] = load(None)
    return _ACTIVE['cfg']


def split_ids(split, cfg=None):
    """Original sample names of the split (file order, blank lines dropped)."""
    c = cfg or active()
    ids = [l.strip() for l in open(c['splits'][split]) if l.strip()]
    pre = c['mirror_prefix']
    if c['mirror'] != 'none' and any(i.startswith(pre) for i in ids):
        raise ValueError(f'{c["name"]}: {split} has original names starting with the mirror prefix {pre!r}; mirror names would collide')
    return ids


def mirror_name(n, cfg=None):
    return (cfg or active())['mirror_prefix'] + n


def is_mirror(n, cfg=None):
    c = cfg or active()
    return c['mirror'] != 'none' and n.startswith(c['mirror_prefix'])


def partner(n, cfg=None):
    c = cfg or active()
    pre = c['mirror_prefix']
    return n[len(pre):] if n.startswith(pre) else pre + n


def names_for(split, cfg=None):
    """Names read by the motion dictionary: in train every original name is followed by its mirror name (files /
    feature); other splits hold original names only."""
    c = cfg or active()
    out = []
    for n in split_ids(split, c):
        out += [n, mirror_name(n, c)] if (split == 'train' and c['mirror'] != 'none') else [n]
    return out


def all_ids(cfg=None):
    """Every motion name of a configured dataset: the three splits plus the train mirror names."""
    c = cfg or active()
    s = set()
    for sp in ('train', 'val', 'test'):
        s |= set(names_for(sp, c))
    return s


def motion_file(n, cfg=None):
    """Name -> motion16 file on disk. With mirror=feature a mirror name maps to the original file (mirrored on features)."""
    c = cfg or active()
    if c['mirror'] == 'feature' and is_mirror(n, c):
        n = partner(n, c)
    return Path(c['motion_dir']) / f'{n}.npy'


def artifact(key, cfg=None):
    c = cfg or active()
    if key not in c['artifacts'] or c['artifacts'][key] is None:
        raise KeyError(f'{c["name"]}: the configuration has no artifact {key}')
    return Path(c['artifacts'][key])
