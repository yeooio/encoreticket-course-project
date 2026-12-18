from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import re,hashlib,json,subprocess,shutil
from lxml import etree as E
import pypdfium2 as pdfium
root=Path(__file__).resolve().parent.parent;docs=root/'course-docs'
out=docs/'提交材料';out.mkdir(exist_ok=True)
stem='信管1242班_202411541233_朱佳燕_16组_基于SpringBoot的电影票务系统设计与实现'
for ext in ['pdf','docx']:shutil.copy2(docs/f'课程报告.{ext}',out/f'{stem}.{ext}')
tracked=subprocess.check_output(['git','ls-files','-z'],cwd=root).decode().split('\0')
roots=['src/','docs/','scripts/','tests/','.mvn/']
names=[n for n in tracked if n and (any(n.startswith(p) for p in roots) or n in ['pom.xml','compose.yaml','.env.example','.gitignore','README.md','CONTEXT.md'])]
names += [str(p.relative_to(root)).replace('\\','/') for p in (root/'course-web').rglob('*') if p.is_file()]
extras=['运行环境说明.md','管理员初始化.md','切换真实影片.ps1','准备答辩场次.ps1','真实影片资料.json','真实影片海报来源.md','答辩场次说明.md','答辩场次清单.json']
names += ['course-docs/'+n for n in extras]
names=sorted(set(names));manifest=[]
pattern=rb'ghp_[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----'
for name in names:
 p=root/name
 assert p.is_file(),name
 assert not any(x in p.parts for x in ['.git','node_modules','target','__pycache__']),name
 data=p.read_bytes();assert not re.search(pattern,data),'发现本机凭据:'+name
 manifest.append({'path':name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
archive=out/(stem+'_源码及运行说明.zip')
with ZipFile(archive,'w',ZIP_DEFLATED) as z:
 for name in names:z.write(root/name,'电影票务系统/'+name)
 z.writestr('电影票务系统/文件校验清单.json',json.dumps(manifest,ensure_ascii=False,indent=2))
with ZipFile(archive) as z:
 assert z.testzip() is None
 assert '电影票务系统/course-web/posters/The_Wandering_Earth.jpg' in z.namelist()
 assert '电影票务系统/course-docs/准备答辩场次.ps1' in z.namelist()
 for item in manifest:assert hashlib.sha256(z.read('电影票务系统/'+item['path'])).hexdigest()==item['sha256']
with ZipFile(docs/'课程报告.docx') as z:
 r=E.fromstring(z.read('word/document.xml'));ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
 t=''.join(r.xpath('//w:t/text()',namespaces=ns));assert '朱佳燕' in t and '陈颖诗' in t
 assert '待填写' not in t and '待两名成员核对' not in t
 assert len(r.xpath('//w:drawing',namespaces=ns))==27
new=pdfium.PdfDocument(docs/'课程报告.pdf');old=pdfium.PdfDocument(docs/'提交收尾前/课程报告.pdf')
review=docs/'提交收尾核查';review.mkdir(exist_ok=True);changed=[]
for i,p in enumerate(new):
 im=p.render(scale=1.3).to_pil().convert('RGB')
 baseline=old[i].render(scale=1.3).to_pil().convert('RGB') if i<len(old) else None
 if baseline is None or baseline.size!=im.size or baseline.tobytes()!=im.tobytes():
  changed.append(i+1);im.save(review/f'page-{i+1:02}.png')
summary={'pdf_pages':len(new),'changed_pages':changed,'source_files':len(names),'archive_bytes':archive.stat().st_size,'source_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root).decode().strip(),'report_figures':27}
(review/'检查结果.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
(out/'提交说明.txt').write_text('上传本目录PDF，并将源码及运行说明ZIP作为附件一并上传。DOCX为可编辑留档。小组一份，A4双面打印PDF、左侧装订。\n分工已按职责填写；教师评分栏留空。报告历史截图日期已说明，现场演示选择26日有效场次。\n',encoding='utf8')
print(json.dumps(summary,ensure_ascii=False))
