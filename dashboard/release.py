"""Stage and validate the updated build script before using it as default."""
from pathlib import Path
import os,subprocess,sys,shutil
here=Path(__file__).resolve().parent
old=here/'publish_review.py'
backup=here/'before_review'/'publish_review.py'
if not backup.exists():shutil.copyfile(old,backup)
s=backup.read_text(encoding='utf-8-sig')
s=s.replace("results=BASE/'review_data'","from study import extend,enrich,load\nresults=BASE/'benchmark'/'selected' if load('district')['passed'] else BASE/'review_data'")
s=s.replace('def evidence():','HOOK,QA=extend(HOOK,QA)\ndef evidence():').replace('return json.dumps(d,allow_nan=False)','return json.dumps(enrich(d),allow_nan=False)')
assert 'extend(HOOK,QA)' in s and 'enrich(d)' in s and 'from study import' in s
stage=here/'stage_review.py'
stage.write_text(s,encoding='utf8')
subprocess.run([sys.executable,'-u',str(stage)],cwd=here.parent,check=True)
os.replace(stage,old)
print('Build script updated')
