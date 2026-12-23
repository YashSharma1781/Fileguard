"""FileGuard: safe, dependency-free file management CLI."""
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
from datetime import datetime
import hashlib
import json
import logging
import shutil
import zipfile
import os
import tempfile

CATEGORIES = {'Documents': {'.pdf','.docx','.txt','.pptx','.xlsx','.csv'}, 'Images': {'.jpg','.jpeg','.png','.gif','.webp'}, 'Videos': {'.mp4','.mkv','.avi'}, 'Audio': {'.mp3','.wav'}, 'Archives': {'.zip','.rar','.7z'}, 'Code': {'.py','.java','.cpp','.js','.html','.css'}}

def logged(method):
    """Decorator that records successful and failed operations."""
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        try:
            result = method(self, *args, **kwargs)
            self.logger.info('%s completed', method.__name__)
            return result
        except Exception:
            self.logger.exception('%s failed', method.__name__)
            raise
    return wrapper

class FileGuard:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve(strict=True)
        if not self.root.is_dir():
            raise ValueError('Choose a directory')
        self.state = self.root / '.fileguard'
        if self.state.is_symlink():
            raise ValueError('Unsafe state directory')
        self.state.mkdir(exist_ok=True)
        self.journal = self.state / 'undo.json'
        self.logger = logging.getLogger('fileguard.' + str(self.root))
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.FileHandler(self.state / 'activity.log', encoding='utf-8')
            handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
            self.logger.addHandler(handler)

    def scan(self):
        """Recursively enumerate regular files, ignoring symlinks and metadata."""
        files = []
        for folder, dirs, names in os.walk(self.root, followlinks=False):
            base = Path(folder)
            dirs[:] = [d for d in dirs if d != '.fileguard' and not (base/d).is_symlink()]
            for name in names:
                p = base/name
                if not p.is_symlink() and p.is_file():
                    files.append(p)
        return sorted(files)

    @staticmethod
    def digest(path):
        h = hashlib.sha256()
        with path.open('rb') as f:
            for chunk in iter(lambda: f.read(1024*1024), b''):
                h.update(chunk)
        return h.hexdigest()

    @logged
    def duplicates(self):
        sizes = defaultdict(list)
        for p in self.scan():
            sizes[p.stat().st_size].append(p)
        candidates = [p for group in sizes.values() if len(group)>1 for p in group]
        groups = defaultdict(list)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for p, digest in zip(candidates, pool.map(self.digest, candidates)):
                groups[(p.stat().st_size, digest)].append(p)
        return [g for g in groups.values() if len(g)>1]

    @logged
    def analyze(self):
        entries = [(p, p.stat().st_size) for p in self.scan()]
        return len(entries), sum(s for _,s in entries), sorted(entries,key=lambda x:x[1],reverse=True)[:10]

    def search(self, name='', extension='', minimum=0):
        return [p for p in self.scan() if name.casefold() in p.name.casefold() and (not extension or p.suffix.lower()=='.'+extension.lower().lstrip('.')) and p.stat().st_size>=minimum]

    def _history(self):
        return json.loads(self.journal.read_text()) if self.journal.exists() else []

    def _save(self, history):
        with tempfile.NamedTemporaryFile(mode='w',dir=self.state,delete=False,encoding='utf-8') as f:
            json.dump(history,f,indent=2)
            name=f.name
        os.replace(name,self.journal)

    def _safe(self, path):
        p = self.root / path
        if not p.resolve().is_relative_to(self.root) or p.is_symlink() or any(a.is_symlink() for a in p.parents if a != self.root):
            raise ValueError('Unsafe path: '+str(p))
        return p

    def plan(self):
        """Organize top-level files only; leave existing folders intact."""
        moves=[]
        reserved=set()
        for p in sorted(self.root.iterdir()):
            if not p.is_file() or p.is_symlink() or p.name.startswith('.'):
                continue
            category=next((c for c,exts in CATEGORIES.items() if p.suffix.lower() in exts),'Other')
            dest=self._safe(Path(category)/p.name)
            i=1
            while dest.exists() or dest in reserved:
                dest=self._safe(Path(category)/f'{p.stem}_{i}{p.suffix}')
                i+=1
            reserved.add(dest)
            moves.append((p,dest))
        return moves

    @logged
    def organize(self):
        history=self._history()
        count=0
        for src,dst in self.plan():
            dst.parent.mkdir(exist_ok=True)
            if dst.exists():
                raise FileExistsError(dst)
            digest=self.digest(src)
            # Hard-link creation refuses existing destinations; then remove original.
            os.link(src,dst)
            try:
                src.unlink()
            except OSError:
                dst.unlink()
                raise
            history.append({'source':str(src.relative_to(self.root)), 'destination':str(dst.relative_to(self.root)), 'digest':digest})
            self._save(history)
            count+=1
        return count

    @logged
    def undo(self):
        history=self._history()
        count=0
        while history:
            item=history[-1]
            src=self._safe(item['source']); dst=self._safe(item['destination'])
            if src.exists() or not dst.is_file() or self.digest(dst)!=item['digest']:
                raise ValueError('Undo stopped: missing, changed or conflicting file: '+str(dst))
            os.link(dst,src)
            try:
                dst.unlink()
            except OSError:
                src.unlink(); raise
            history.pop(); self._save(history); count+=1
        return count

    @logged
    def backup(self):
        files=self.scan()
        target=self.state / ('backup_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.zip')
        try:
            with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED) as archive:
                for p in files:
                    archive.write(p,p.relative_to(self.root))
        except Exception:
            target.unlink(missing_ok=True); raise
        return target

    def close(self):
        for handler in self.logger.handlers[:]:
            handler.close(); self.logger.removeHandler(handler)

def main():
    try:
        guard=FileGuard(input('Directory to manage: ').strip().strip('"'))
    except (OSError,ValueError) as e:
        print(e); return
    try:
        while True:
            print('\nFILEGUARD\n1 Scan  2 Organize  3 Duplicates  4 Storage\n5 Search  6 Backup  7 Undo  8 Logs  9 Exit')
            choice=input('Choice: ').strip()
            try:
                if choice=='1':
                    files=guard.scan(); print(f'{len(files)} files'); print(*files,sep='\n')
                elif choice=='2':
                    for a,b in guard.plan(): print(a.name,'->',b.relative_to(guard.root))
                    if input('Apply these moves? [y/N] ').lower()=='y': print('Moved:',guard.organize())
                elif choice=='3':
                    groups=guard.duplicates(); print(f'{len(groups)} duplicate groups')
                    for group in groups: print('\nGroup:',*group,sep='\n')
                elif choice=='4':
                    n,total,largest=guard.analyze(); print(f'{n} files, {total/1048576:.2f} MiB')
                    for p,s in largest: print(f'{s/1048576:.2f} MiB | {p.name}')
                elif choice=='5':
                    print(*guard.search(input('Name contains: '),input('Extension (optional): '),int(input('Minimum bytes [0]: ') or 0)),sep='\n')
                elif choice=='6': print('Backup:',guard.backup())
                elif choice=='7':
                    if input('Undo recorded moves? [y/N] ').lower()=='y': print('Restored:',guard.undo())
                elif choice=='8': print((guard.state/'activity.log').read_text())
                elif choice=='9': break
                else: print('Invalid choice')
            except (OSError,ValueError) as e: print('Operation stopped:',e)
    except (KeyboardInterrupt,EOFError): print('\nExiting')
    finally: guard.close()

if __name__=='__main__': main()
