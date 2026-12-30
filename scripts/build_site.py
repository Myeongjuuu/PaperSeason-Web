"""Build a consistent static release with content-versioned asset URLs."""
from pathlib import Path
import hashlib
import re
import shutil

ROOT=Path(__file__).resolve().parents[1]
ASSETS=['styles.css','time-format.js','schedule-ui.js','i18n.js','conferences.js','app.js','personal.js','catalog.js','workshop-venues.js','submission-ui.js','catalog-ui.js']

def build(root=ROOT,destination=None):
    destination=destination or root/'_site';destination.mkdir(parents=True,exist_ok=True)
    versions={name:hashlib.sha256((root/name).read_bytes()).hexdigest()[:12] for name in ASSETS}
    for name in ASSETS+['.nojekyll']:shutil.copyfile(root/name,destination/name)
    for name in ['index.html','all.html','workshops.html']:
        html=(root/name).read_text(encoding='utf-8')
        for asset,version in versions.items():
            html=re.sub(r'((?:src|href)="'+re.escape(asset)+r')(?:\?[^" ]*)?"',lambda m:m[1]+'?v='+version+'"',html)
        (destination/name).write_text(html,encoding='utf-8')
    (destination/'data').mkdir(exist_ok=True)
    for path in (root/'data').glob('*.json'):shutil.copyfile(path,destination/'data'/path.name)
    return versions

if __name__=='__main__':build()
