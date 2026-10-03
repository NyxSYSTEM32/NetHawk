"""Atomic local diagnostic snapshots, independent of the installation folder."""
import json
import re
from pathlib import Path

class ReportStore:
    def __init__(self, folder, limit=50):
        self.folder=Path(folder); self.limit=limit

    def load(self):
        jobs={}
        if not self.folder.exists(): return jobs
        for path in sorted(self.folder.glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True):
            try:
                if not re.fullmatch(r'[a-f0-9]{24}',path.stem) or path.stat().st_size>3_000_000:continue
                data=json.loads(path.read_text(encoding='utf-8'))
                if not isinstance(data,dict) or data.get('id')!=path.stem or not isinstance(data.get('name'),str):continue
                if data.get('running'):
                    data.update(running=False,stage='Interrupted',interrupted=True)
                jobs[path.stem]=data
                if len(jobs)>=self.limit:break
            except (OSError,ValueError):continue
        return dict(reversed(list(jobs.items())))

    def save(self, job):
        ident=job['id']
        if not re.fullmatch(r'[a-f0-9]{24}',ident):raise ValueError('Invalid report ID')
        self.folder.mkdir(parents=True,exist_ok=True)
        path=self.folder/(ident+'.json');temporary=path.with_suffix('.tmp')
        temporary.write_text(json.dumps(job,ensure_ascii=False),encoding='utf-8')
        temporary.replace(path)
        paths=sorted((p for p in self.folder.glob('*.json') if re.fullmatch(r'[a-f0-9]{24}',p.stem)),key=lambda p:p.stat().st_mtime,reverse=True)
        for older in paths[self.limit:]:older.unlink()
