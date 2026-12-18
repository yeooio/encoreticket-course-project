from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from copy import deepcopy
from lxml import etree as E
import shutil,json,re,subprocess,hashlib
root=Path(__file__).resolve().parent.parent;docs=root/'course-docs'
backup=docs/'提交收尾前';backup.mkdir(exist_ok=True)
for name in ['课程报告.docx','课程报告.pdf','课程报告草稿.md']:
 if not (backup/name).exists():shutil.copy2(docs/name,backup/name)
with ZipFile(backup/'课程报告.docx') as z:parts={n:z.read(n) for n in z.namelist()}
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
r=E.fromstring(parts['word/document.xml']);tables=r.xpath('//w:body/w:tbl',namespaces=ns)
def settext(p,s):
 ts=p.xpath('.//w:t',namespaces=ns)
 if not ts:
  run=E.SubElement(p,'{'+ns['w']+'}r');ts=[E.SubElement(run,'{'+ns['w']+'}t')]
 ts[0].text=s
 for t in ts[1:]:t.text=''
roles=[('朱佳燕','项目统筹、总体架构与数据库设计；选座、订单、模拟支付、票券与退款；系统整合、报告统稿。'),('陈颖诗','用户注册与登录、影片与场次展示、个人资料与密码管理；相关功能测试、页面截图整理及报告对应内容。')]
rows=tables[2].findall('w:tr',ns)
for row,(name,role) in zip(rows[1:],roles):
 cells=row.findall('w:tc',ns)
 for c,t in zip(cells[:2],[name,role]):
  ps=c.findall('w:p',ns);settext(ps[0],t)
  for p in ps[1:]:settext(p,'')
for p in r.xpath('//w:body/w:p',namespaces=ns):
 t=''.join(p.xpath('.//w:t/text()',namespaces=ns))
 if t.startswith('题目：'):
  pr=p.find('w:pPr',ns)
  if pr is None:pr=E.SubElement(p,'{'+ns['w']+'}pPr')
  for e in pr.findall('w:ind',ns):pr.remove(e)
  jc=pr.find('w:jc',ns)
  if jc is None:jc=E.SubElement(pr,'{'+ns['w']+'}jc')
  jc.set('{'+ns['w']+'}val','center')
  for e in reversed(p.xpath('.//w:t',namespaces=ns)):
   e.text=(e.text or '').rstrip()
   if e.text:break
 if t=='小组成员得分：':settext(p,'第16组小组成员及分工（得分由教师填写）：')
 if t.startswith('已支付订单、有效票券及退款结果见'):
  settext(p,'已支付订单、有效票券及退款结果见图 4-12 至图 4-14。报告页面截图为2026年12月13日采集的真实测试记录，主要使用12月14日放映场次；支付成功和有效票券截图采集于退款之前，退款结果和作废票券截图采集于退款之后。页面样式在测试后作过统一调整，部分过程截图保留测试时的外观。12月25日答辩演示另使用已准备的12月25日晚间及26日场次，历史截图日期不作改写。')
parts['word/document.xml']=E.tostring(r,xml_declaration=True,encoding='UTF-8',standalone=True)
with ZipFile(docs/'课程报告.docx','w',ZIP_DEFLATED) as z:
 for name,data in parts.items():z.writestr(name,data)
s=(backup/'课程报告草稿.md').read_text(encoding='utf-8-sig')
s=s.replace('班级：待填写','班级：信管1242').replace('组长学号：待填写','组长学号：202411541233').replace('组长姓名：待填写','组长姓名：朱佳燕').replace('小组成员及实际分工：待两名成员核对后填写','小组：第16组，朱佳燕、陈颖诗。\n\n| 姓名 | 职责分工 |\n| --- | --- |\n'+''.join(f'| {n} | {v} |\n' for n,v in roles))
s=re.sub(r'已支付订单、有效票券及退款结果见图 4-12 至图 4-14。[^\n]*','已支付订单、有效票券及退款结果见图 4-12 至图 4-14。截图为2026年12月13日采集的真实测试记录，主要使用12月14日场次；已支付及有效票券采集于退款前，其余为退款后的状态。部分过程图保留测试时外观。12月25日答辩另使用25日晚间及26日场次，历史截图日期不改写。',s)
(docs/'课程报告草稿.md').write_text(s,encoding='utf8')
print('分工表及截图时间说明已写入Word与Markdown')
