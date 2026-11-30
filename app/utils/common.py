from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def get_resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller."""
    try:
        base_path = Path(sys._MEIPASS)
        return base_path / relative_path
    except Exception:
        base_path = Path(__file__).resolve().parent.parent.parent
        return base_path / relative_path


APP_NAME = 'easymode'
_LEGACY_DATA_DIR_NAMES = ('Raidstead', 'BasePilot', 'ClashAutoLoot')
_migration_checked = False


def _legacy_data_dirs():
    dirs = []
    for name in _LEGACY_DATA_DIR_NAMES:
        if sys.platform == 'win32':
            local = os.environ.get('LOCALAPPDATA')
            if local:
                dirs.append(Path(local) / name)
                continue
        dirs.append(Path.home() / '.local' / 'share' / name)
    return dirs


def _copy_profile_data(old_dir, new_dir):
    """Copy saved preferences, templates, and raid history without overwriting them."""
    for name in ('settings.json', 'player_list.json', 'window.json'):
        source, destination = old_dir / name, new_dir / name
        if source.is_file() and not destination.exists():
            try:
                ensure_dir(new_dir)
                shutil.copy2(source, destination)
            except OSError:
                pass
    for name in ('templates', 'loot_history'):
        source, destination = old_dir / name, new_dir / name
        if source.is_dir() and not destination.exists():
            try:
                shutil.copytree(source, destination)
            except OSError:
                pass


def _maybe_migrate_legacy_data(new_dir):
    """Copy saved data once from earlier data directories, including named profiles."""
    global _migration_checked
    if _migration_checked:
        return
    _migration_checked = True
    marker = new_dir / '.legacy-data-migrated'
    if marker.exists():
        return
    legacy_dirs = [path for path in _legacy_data_dirs() if path.is_dir()]
    if not legacy_dirs:
        return
    for old_dir in legacy_dirs:
        _copy_profile_data(old_dir, new_dir)
        for old_profile in (old_dir / 'profiles').glob('*'):
            if old_profile.is_dir():
                _copy_profile_data(old_profile, new_dir / 'profiles' / old_profile.name)
    try:
        ensure_dir(new_dir)
        marker.touch()
    except OSError:
        pass


PROFILE_ENV = 'EASYMODE_PROFILE'


def get_base_app_data_dir():
    """The main profile's data directory (Windows: LOCALAPPDATA\\easymode)."""
    if sys.platform == 'win32':
        local = os.environ.get('LOCALAPPDATA')
        if local:
            path = Path(local) / APP_NAME
        else:
            path = Path.home() / '.local' / 'share' / APP_NAME
    else:
        path = Path.home() / '.local' / 'share' / APP_NAME
    _maybe_migrate_legacy_data(path)
    return path


def get_profile_name():
    """The profile this process runs under, or ``''`` for the main one."""
    raw = (os.environ.get(PROFILE_ENV) or os.environ.get('RAIDSTEAD_PROFILE')
           or os.environ.get('BASELOOTER_PROFILE') or os.environ.get('BASEPILOT_PROFILE', ''))
    return _sanitise_profile(raw)


def _sanitise_profile(name):
    """A profile name reduced to something safe to put in a path (``''`` if nothing is left)."""
    keep = [c for c in str(name or '').strip() if c.isalnum() or c in ' -_']
    return ''.join(keep).strip()[:40]


def get_user_app_data_dir():
    """Per-user writable data for this process — the profile's directory when one is set."""
    base = get_base_app_data_dir()
    profile = get_profile_name()
    if not profile:
        return base
    path = base / 'profiles' / profile
    _seed_profile(base, path)
    return path


_seeded_profiles = set()


def _seed_profile(base_dir, profile_dir):
    """Start a brand-new profile from the main one's settings — but never its window pin."""
    key = str(profile_dir)
    if key in _seeded_profiles:
        return
    _seeded_profiles.add(key)
    if (profile_dir / 'settings.json').exists() or not base_dir.is_dir():
        return None
    ensure_dir(profile_dir)
    for name in ['settings.json', 'player_list.json']:
        src = base_dir / name
        if src.is_file() and not (profile_dir / name).exists():
            try:
                shutil.copy2(src, profile_dir / name)
            except OSError:
                pass


def user_template_dirs():
    """Where a run looks for captured templates, nearest first."""
    dirs = []
    for d in (get_user_app_data_dir(), get_base_app_data_dir()):
        path = d / 'templates'
        if path not in dirs:
            dirs.append(path)
    return dirs


def get_log_path():
    """Path to the rotating ``easymode.log`` in the current profile."""
    directory = get_user_app_data_dir()
    ensure_dir(directory)
    return directory / 'easymode.log'


get_autoloot_log_path = get_log_path


def get_template_path(template_name):
    """Return ``templates/<16_10|16_9>/…`` for the active aspect."""
    from app.config import Config

    sub = Config().aspect_key
    for root in user_template_dirs():
        override = root / sub / template_name
        if override.is_file():
            return override
    return get_resource_path(f'templates/{sub}/{template_name}')


def ensure_dir(path):
    """Ensure a directory exists."""
    path.mkdir(parents=True, exist_ok=True)
