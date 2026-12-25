from pathlib import Path
import csv
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image,ImageDraw,ImageFont
O=Path('innovation')
name='研究内容二-指定说话人身份核验完整实验报告-E1-E10'
def read(s):
 with (O/(s+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
doc=Document(); sec=doc.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.left_margin=sec.right_margin=Cm(2.25);sec.top_margin=Cm(2.3);sec.bottom_margin=Cm(2.1)
navy='173552';teal='106E70';grey='496279'
def font(r,n,col=navy,b=False):
 r.font.name='Calibri';r._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'微软雅黑')
 r.font.size=Pt(n);r.font.color.rgb=RGBColor.from_string(col);r.bold=b
def line(p,s,n=11,col=navy,b=False,after=6,spacing=19):
 p.paragraph_format.line_spacing=Pt(spacing);p.paragraph_format.space_after=Pt(after);p.paragraph_format.space_before=Pt(0)
 font(p.add_run(str(s)),n,col,b)
line(sec.header.paragraphs[0],'语音安全研究     /     02     指定说话人身份核验                                             实验报告     E1–E10',9,grey)
f=sec.footer.paragraphs[0];f.alignment=2;line(f,'ASVspoof 2019 LA      /      ',9,grey)
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');f._p.append(fld)
md=[]
def page(k,title):
 p=doc.add_paragraph();p.paragraph_format.page_break_before=bool(md);line(p,k,10,teal,True,3)
 line(doc.add_paragraph(style='Heading 1'),title,18,navy,True,10,30)
 md.append(('## ' if md else '# ')+title+'\n\n'+k)
def h(s):
 p=doc.add_paragraph(style='Heading 2');line(p,s,13,teal,True,4,23);p.paragraph_format.space_before=Pt(6);md.append('### '+s)
def p(s):line(doc.add_paragraph(),s,11,'22394C',False,7,19);md.append(s)
def note(s):line(doc.add_paragraph(),s,9,grey,False,5,15);md.append(s)
def table(head,rows,width=None):
 data=[head.split('|')]+[list(map(str,r)) for r in rows]
 t=doc.add_table(rows=0,cols=len(data[0]));t.autofit=False
 if not width:width=[5]+[11.5/(len(data[0])-1)]*(len(data[0])-1)
 for col,w in zip(t.columns,width):col.width=Cm(w)
 for i,r in enumerate(data):
  row=t.add_row()
  if not i:row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
  for j,(cell,v) in enumerate(zip(row.cells,r)):
   cell.width=Cm(width[j]);sh=OxmlElement('w:shd');sh.set(qn('w:fill'),navy if not i else ('E8F2F4' if i%2 else 'F4F7FA'));cell._tc.get_or_add_tcPr().append(sh)
   a=cell.paragraphs[0];a.alignment=2 if j else 0;line(a,v,9.5,'FFFFFF' if not i else navy,not i,2,16);a.paragraph_format.space_before=Pt(2)
 md.append('\n'.join('| '+' | '.join(r)+' |' for r in [data[0],['---']*len(data[0]),*data[1:]]))
def fig(path,cap):
 a=doc.add_paragraph();a.paragraph_format.space_after=Pt(1);a.add_run().add_picture(str(path),width=Cm(16.35));md.append('!['+cap+']('+path.as_posix()+')');note(cap)
metrics='miss nt known held'.split()
hdr='方法|本人误拒|普通冒认|已知伪造|留出伪造'
def counts(r):return [int(r[j]) for j in metrics]
def total(rows):return [sum(v) for v in zip(*map(counts,rows))]
def methods(file,keys):
 d={r['method']:r for r in read(file)}
 table(hdr,[[k,*counts(d[k])] for k in keys.split()])
page('研究内容二    /    完整实验报告     ·     E1—E10','指定说话人身份核验与伪造语音联合判决')
p('当系统既要确认“声音是否属于声明人”，又要辨别“录音是否真实”时，放宽身份门槛可能让更多普通冒认者通过。本研究考察能否在这一门槛附近利用参考说话人的得分分布，减少普通冒认，同时跟踪本人误拒与伪造误接的变化。')
h('独立评测的主要发现')
p('在 ASVspoof 2019 LA 独立评测集上，候选方案将普通冒认误接从 511 次降至 408 次，误接率相对降低 20.16%。伪造误接只减少 3 次，现有数据不足以说明未知伪造防御得到提升。')
table('试验类型|试验次数|双阈值基线|候选方案|差值（百分点）',[['本人误拒','5,370','3.1844%','3.1099%','−0.0745'],['非目标真人误接','33,327','1.5333%','1.2242%','−0.3091'],['伪造语音误接','63,882','2.4232%','2.4185%','−0.0047']],[3.8,2.4,3.2,3,4.1])
note('差值为候选方案减基线，负值表示错误减少。三行分母不同，不合并为单一准确率。')
h('从问题到验证')
p('前期基线确认 ECAPA-TDNN 可以核验真人身份，但仅凭声音相似度会接受大量伪造。E1—E5 分析两路得分和阈值选择的影响，E6—E7.2 在开发集选择局部尺度调整方案。')
p('E8 在评测前冻结判决规则。E9 使用同一批独立评测结果，识别错误变化来自哪一路。E10 返回开发集检查组件贡献，不构成第二次独立验证。')
h('研究贡献与适用范围')
p('当前证据支持将研究重点放在联合判决中的普通冒认风险控制。局部复核和参考群体归一化均有相关工作，本文考察的是它们在指定说话人任务中的具体组合及取舍。')
note('阅读指引　基线与协议见第 2 页，开发集探索见第 3—6 页，独立评测及配对分析见第 7—9 页，组件消融与结论见第 10—11 页。')
page('01    /    研究设计','数据划分、身份基线与评价口径')
h('一条试验如何判定')
p('每条试验由声明身份和待核验音频组成。只有本人真实语音应被接受。其他真人冒用该身份称为普通冒认，合成或转换语音冒用该身份称为伪造冒认。同一录音可对应多个声明，试验数不同于音频数。')
table('数据用途|声明身份|本人|其他真人|伪造|合计',[['开发集每组',10,1484,5768,22296,29548],['独立评测',48,5370,33327,63882,102579]],[3.5,2.6,2.1,2.8,2.7,2.8])
note('开发集伪造 A01—A06 每类 3,716 次。独立评测 A07—A19 每类 4,914 次，含注册音频共核对 71,933 个文件。')
h('注册模板与得分复核')
p('采用 SASV 2022 官方基线提供的冻结 ECAPA-TDNN。16 kHz 单声道音频取前 64,600 点，短录音循环补齐。联合实验对同一人的注册嵌入取算术平均，再与待测嵌入计算余弦相似度。RawNet2 提供真人类别得分，分数越高越倾向真实。')
table('身份特征来源|真人 SV EER|伪造 SPF EER|联合 SASV EER',[['官方特征复算','1.8551%','20.2830%','17.3710%'],['本地重提取','1.8551%','20.2817%','17.3603%']],[4.8,3.5,3.9,4.3])
note('三项 EER 分别以其他真人、伪造及二者合并作为负类。EER 随阈值扫描取得，后文冻结阈值下的错误率与它不可直接比较。')
h('注册语音数量的影响')
p('10 名注册人共 142 条录音。注册敏感性实验先逐条归一化，再等权平均。每种数量按 100 组清单配对比较，单条、三条、五条、十一条的平均真人 EER 分别为 3.9455%、2.0475%、1.9359%、1.8390%。最大收益来自单条增加到三条。')
p('一致性加权在三条注册时把 EER 标准差从 0.2717 降到 0.2648 个百分点，平均 EER 却升至 2.0572%。后续保留等权方案。注册敏感性实验与联合核验使用的向量归一化顺序不同。')
page('02    /    E1—E2','六类留出攻击暴露了不同的判决弱点')
p('每次从训练数据中去掉一种生成方法，使用对应 RawNet2 第 5 轮权重。逐一留出 10 个声明身份，校准时排除该身份、重叠音频与留出攻击。每折本人误拒预算取校准本人次数的 1.9% 向下取整。六组共 60 折，跨组重复使用部分试验。')
h('E1　双阈值放行后还剩多少区分信息')
mech=read('mechanism');lin=read('linear_six')
table('攻击|双阈值误接|放宽新增|身份 AUC|真实性 AUC|线性误接',[[r['attack'],r['both'],r['added'],r['inside_auc_s'],r['inside_auc_c'],x['held']] for r,x in zip(mech,lin)],[1.7,3.1,2.6,2.8,3.3,3])
note('“放宽新增”以单独身份门槛为参照。条件 AUC 仅在双阈值放行的本人和留出伪造之间计算，属于事后诊断。A01 仅两次误接，排序估计不稳定。')
fig(O/'joint_six.png','图 1　两路得分相对各折门槛的分布。横轴为身份余量，纵轴为真实性 logit 余量，右上角红点为伪造误接。')
p('A04 放行后身份得分的 AUC 接近 0.5，真实性仍有排序信息。A06 的情况相反。攻击编号只用于解释结果，实际核验不能据此挑选规则。')
page('03    /    E2—E3','区分身份排序与真实性门槛的影响')
h('E2　两路得分直接融合的局限')
p('按折标准化身份余弦分数与真实性得分的 logit，以本人、其他真人、已知伪造总权重 2∶1∶1 拟合逻辑回归。A03 的误接由 190 降至 152，A04 却由 1,207 增至 2,713。这一配置未能稳定替代双阈值。')
d45=read('e45_summary')
table(hdr,[[m,*total([r for r in d45 if r['method']==m])] for m in ['dual','floor','local_z']]+[['线性融合',*total(lin)]])
note('开发集四项计数的合计分母依次为 8,904、34,608、111,480、22,296。每次留出中其余五类均为已知攻击。')
h('E3　固定一路，再替换另一路')
p('dual 要求身份与真实性同时达标。floor 保留原身份门槛以上的通过资格，仅在门槛下方 0.05 内按原分重排。local_z 在同一区间用参考群体均值和标准差进行标准化。先固定 floor 的真实性门槛，换用 local_z 身份判决得到 swap，再替换真实性门槛。')
pairs=read('e3_pairs')
def pair(a,b,c):
 z=[r for r in pairs if (r['attack'],r['base'],r['new'],r['group'])==(a,b,c,'held')]
 assert len(z)==10
 return ' / '.join(str(sum(int(r[j]) for r in z)) for j in ['added','blocked'])
table('留出|dual → local_z|floor → swap|swap → local_z',[[a,pair(a,'dual','local_z'),pair(a,'floor','swap'),pair(a,'swap','local_z')] for a in [r['attack'] for r in mech]],[2,5,4.5,5])
note('每格为新增误接 / 新拦截。swap 仅用于归因，未强制对齐本人误拒。第一步包含身份排序和门槛的共同变化。')
p('A03 净增 62 次中有 60 次发生在真实性门槛变化时。A06 身份侧少误接 120 次，真实性侧又增加 2 次。A05 的 floor 已比 dual 少误接 76 次，改为 local_z 后只保留 45 次净收益。')
page('04    /    E4—E6','分配误拒预算与约束联合选阈')
h('E4　两路等分预算')
p('身份门槛先消耗一部分本人误拒预算，再在身份通过的本人中选择真实性门槛。等分方案选择最接近 50% 的可行身份份额。每个本人只计一次误拒。校准时的预算相同，测试时实际误拒仍会不同。')
h('E5　按均值或最坏类别选阈')
p('内层再留出身份，在 0% 至 100% 间每隔 10 个百分点比较一次。nested_mean 最小化普通冒认率与已知攻击平均误接率之和，nested_max 最小化普通冒认及各已知攻击中的最大误接率。direct_max 直接在校准集遍历可行原始门槛。')
table(hdr,[[m,*total([r for r in d45 if r['method']==m])] for m in ['dual','equal','nested_mean','nested_max','direct_max']])
p('等分预算使留出误接少了 186 次，但普通冒认多了 243 次。仅 A04 就减少 270 次，其他五类合计增加 84 次。最坏类别优化也未在留出攻击上获得一致收益。')
h('E6　为普通冒认设置上限')
p('在相同本人误拒预算下，完整方案 full 限制普通冒认数及已知伪造误接数不高于基线，并要求真实性门槛不低于基线。在可行候选中先最小化最差已知攻击误接率，再按整体错误代价等规则处理并列。')
p('六组留出误接从 2,685 降至 2,565。A04 贡献 113 次，占净减少量的 94.2%。60 折中 42 折沿用基线参数，仅 3 折没有其他可行候选。其余 18 折采用局部标准化。')
note('所有约束只使用校准试验。已知攻击的类别标签仅用于校准，测试阶段不需要事先判断攻击编号。')
page('05    /    E7、E7.1、E7.2','哪些约束和得分变换值得保留')
h('E7　依次移除约束')
methods('e67_totals','full no_nt no_known no_cm unconstrained no_z')
p('去除普通冒认约束后，留出伪造少误接 55 次，但普通冒认多了 236 次。分别去掉已知伪造上限或真实性门槛下限，留出误接均未变化。去掉局部标准化候选后，60 折均选择原始基线。')
h('E7.1—E7.2　精简约束并替换局部得分')
p('在统一的本人误拒预算下，nt_only 系列只额外限制普通冒认。对待测语音与 20 名参考说话人的余弦分数求均值 μ 和标准差 σ。设声明身份相似度为 s，局部候选依次比较原分 s、中心化 s−μ、标准化 (s−μ)/σ 及尺度缩放 s/σ。')
methods('e71_e72_totals','nt_only_raw nt_only_center nt_only nt_only_scale full_scale')
note('nt_only 使用标准化，full_scale 保留 E6 全部约束。表中为包含候选选择及回退机制的策略结果。')
h('冻结前的选择依据')
p('nt_only_scale 相比原始 dual 少误接 238 次留出伪造，其他三项计数也下降。A01—A06 的留出误接依次为 2、27、172、1,086、702、458 次。开发集用于反复比较方案，不能据此推断新攻击上的改善幅度。')
p('最终方案在校准阶段比较双阈值、局部原分和局部缩放。原身份门槛以上保留身份通过资格，低于门槛 0.05 以上的低分样本直接拒绝，仅对中间区间重排。所有放行仍需通过真实性检测。')
page('06    /    E8','独立评测：普通冒认误接减少 103 次')
p('使用完整训练集 RawNet2 第 5 轮权重，在完整开发集选阈并保存 frozen.json。身份参考门槛为 0.444988。候选方案选中局部尺度缩放，局部阈值为 4.523560。真实性门槛从双阈值的 0.057129 调整为 0.058843。两个身份得分的量纲不同。')
ev={(r['method'],r['group']):r for r in read('e8_full05/summary')}
new='nt_only_scale'
kinds=['target','nontarget','spoof']
def err(m,g):return int(ev[m,g]['errors'])
table('冻结方法|本人误拒|普通冒认|伪造误接',[[m,*[f"{err(m,g):,}  ({float(ev[m,g]['error_pct']):.2f}%)" for g in kinds]] for m in ['ECAPA','dual','local_z','nt_only_raw',new]],[4.1,3.8,3.8,4.8])
note('独立评测使用 48 个注册身份，共 102,579 次试验。nt_only_raw 与 dual 在完整开发集上选择相同的判决参数。')
h('为什么增加真实性检测后普通冒认反而上升')
p('单独 ECAPA 的普通冒认为 364 次。双阈值方案为控制本人误拒，将身份门槛从 0.444988 放宽至 0.429937，普通冒认达到 511 次。若身份门槛不变，增加一道必须满足的条件只会缩小通过集合。')
p('尺度方案的普通冒认为 408 次，较双阈值少 103 次，相当于抵消了新增 147 次的 70.07%，仍比单独 ECAPA 多 44 次。该比例描述净计数，不能解释为同一批错误被逐条挽回。')
h('比较对象决定结论')
p('相对 local_z，尺度方案多误拒 5 次本人、多误接 44 次普通冒认，但少误接 107 次伪造。因而无法宣称尺度方案在所有指标上都占优。')
p('候选方案实际本人误拒率为 3.1099%，高于开发集 1.9% 的校准预算。结果说明冻结工作点发生迁移，应用时需要单独核验使用条件。')
page('07    /    E8 分组结果','六类攻击的改善被 A19 部分抵消')
p('每类攻击包含 4,914 次声明试验。差值按候选方案减原始双阈值计算，负数表示伪造误接减少。新增与纠正来自 E9 同一试验的配对记录。')
pairs9={ (r['group'],r['old'],r['new']):r for r in read('e9_pairs')}
tab=[]
for i in range(7,20):
 g=f'A{i:02d}';r=pairs9[g,'dual',new]
 assert err(new,g)-err('dual',g)==int(r['delta_errors'])
 tab.append([g,err('dual',g),err(new,g),r['fixed'],r['lost'],r['delta_errors']])
table('攻击|原始误接|改进误接|纠正|新增|净变化',tab+[['合计',1548,1545,85,82,'−3']],[2.2,3.2,3.2,2.5,2.5,2.9])
h('两种不同的困难')
p('A08 的残余错误最多，1,014 次占全部伪造误接的 65.63%。A19 的退步最大，纠正 12 次、增加 33 次。六类攻击共减少 24 次，A19 增加 21 次，其余六类持平。')
h('48 个声明身份的差异')
p('普通冒认方面，22 人改善、21 人持平、5 人退步。伪造误接方面，26 人改善、9 人持平、13 人退步。改善者合计少 50 次，退步者多 47 次。身份层面的净变化与逐条配对的纠正数和新增数含义不同。')
note('分攻击结果用于事后解释，不能据此为 A08 或 A19 设置专用参数后再声称同一评测集仍是独立验证。')
page('08    /    E9','配对分析：收益来自判决的哪一步')
p('按试验对齐 E8 冻结判决，核对总体和逐身份计数。按声明身份进行 10,000 次有放回重采样，每次汇总所抽身份的错误数和试验数，计算两种错误率之差，取 2.5% 与 97.5% 分位点。')
table('错误类别|纠正|新增|净变化|差值及 95% 区间（百分点）',[['本人误拒',11,7,'−4','−0.0745  [−0.2203, 0.0567]'],['普通冒认',135,32,'−103','−0.3091  [−0.4801, −0.1375]'],['伪造误接',85,82,'−3','−0.0047  [−0.0600, 0.0620]']],[3,1.9,1.9,2.3,7.4])
im=Image.new('RGB',(1520,420),'white');dr=ImageDraw.Draw(im)
ft=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',32)
def X(v):return int(1230+1900*v)
for k in range(-5,2):
 x=X(k/10);dr.line((x,25,x,322),fill='#567084' if k==0 else '#DAE3E6',width=4 if k==0 else 2);dr.text((x,355),f'{k/10:.1f}',fill='#42546A',font=ft,anchor='mm')
for j,(g,label) in enumerate(zip(kinds,['本人误拒','普通冒认','伪造误接'])):
 r=pairs9[g,'dual',new];y=70+105*j;col='#087975' if j==1 else '#416486'
 dr.text((8,y),label,fill=col,font=ft,anchor='lm');lo,mid,hi=[X(float(r[u])) for u in ['low95_pp','delta_pp','high95_pp']]
 dr.line((lo,y,hi,y),fill=col,width=8)
 for x in [lo,hi]:dr.line((x,y-15,x,y+15),fill=col,width=5)
 dr.ellipse((mid-13,y-13,mid+13,y+13),fill=col)
im.save(O/'E9_interval_report.png')
fig(O/'E9_interval_report.png','图 2　候选方案与双阈值基线的错误率差，单位为百分点。点为估计值，线段为 95% 区间。')
h('交叉替换冻结参数')
p('先换身份判决，普通冒认减少 103 次，伪造误接增加 12 次。再换真实性门槛，伪造误接减少 15 次。反向替换时，真实性侧先减少 14 次伪造误接，身份侧再增加 11 次。两种顺序下普通冒认的净改善均来自身份侧。')
p('身份侧同时改变了局部排序与阈值，不能把全部收益归因于标准差缩放。A19 的身份侧增加 24 至 25 次误接，真实性侧减少 3 至 4 次。')
note('同一录音可能用于多个声明身份，按身份重采样不能完全处理这种依赖。区间不涵盖训练种子或攻击类型的变化。本人及伪造两项区间跨零，不支持等效或非劣结论。')
page('09    /    E10','局部缩放的贡献与回退策略的代价')
p('返回开发集，在相同本人误拒预算、普通冒认上限与候选排序准则下，改变是否局部调整、是否按标准差缩放。严格模式固定得分形式，策略模式允许在校准阶段选择其他候选。')
h('四组共同可行的 12 折')
rows=read('e10_summary')
table('严格对照|可行折数|本人误拒|普通冒认|已知伪造|留出伪造',[[label,r['feasible']+'/60',*counts(r)] for label,r in zip(['A　原始得分','B　局部原分','C　全局缩放','D　局部缩放'],[x for x in rows if x['mode']=='strict' and x['attack']=='all'])],[4,2.3,2.5,2.5,2.6,2.6])
p('C 仅 12 折找到满足约束的候选，限制了四组比较。12 折中 7 折来自 A05，6 折对应同一声明身份 LA_0072，二者有重叠。C 的普通冒认最低，但本人误拒达 129 次。该子集不足以证明普遍的交互增益。')
h('三组固定形式与实际选择策略的 60 折比较')
det=read('e10_details')
out=[]
for mode,arm,title in [('strict','A','A　原始得分'),('strict','B','B　局部原分'),('strict','D','D　固定局部缩放'),('policy','D','D　允许回退')]:
 sub=[r for r in det if r['arm']==arm and r['mode']==mode]
 assert len(sub)==60 and all(r['feasible']=='1' for r in sub)
 out.append([title,*total(sub)])
table(hdr,out)
note('三组固定形式均有 60 折可用。上表从逐折明细补充汇总，不能与 12 折表直接比较绝对数。')
p('固定 D 相对固定 B 的四项错误分别减少 19、181、149、261 次。这支持在局部加入尺度信息的开发集价值。允许回退的 D 有 38 折选缩放、22 折选原始得分，B、C 策略均未选中其专属候选。')
p('允许回退比固定 D 多误拒 15 次、多误接普通冒认 134 次和留出伪造 92 次。固定 D 的优势来自事后开发集汇总。E8 验证的是允许回退的规则，不能用其结果替代固定 D 的新数据验证。')
page('10    /    综合结论与复核索引','可支持的研究结论与证据边界')
h('研究结论')
p('在冻结的完整基线与候选方案之间，最明确的改善是普通冒认误接率从 1.5333% 降至 1.2242%。E9 的配对区间支持这一方向。伪造误接率从 2.4232% 变为 2.4185%，差异很小，尚无充分证据表明对未知伪造的防御增强。')
p('局部缩放在当前开发集比全局缩放更容易满足校准约束。与固定局部原分比较，固定局部缩放的四项汇总错误均下降。是否保留回退、能否推广到其他数据集仍需独立确认。')
h('用于开题报告的研究内容表述')
p('针对指定说话人联合核验中身份门槛放宽可能引入的普通冒认风险，拟利用待测语音与参考说话人群体的相似度离散程度，对身份判决边界附近的语音进行局部得分调整。在本人误拒预算和非目标真人误接约束下确定联合判决门槛，分析其对普通冒认与伪造冒认的影响。')
h('实验文件索引')
note('相对路径起点为本报告所在的 asv05 目录。除注册基线外，下列文件均在 innovation 子目录中。')
note('基线　研究内容二-阶段报告-第三版.md、dev_scores.csv、paired_results.csv、window_summary.csv')
note('E1—E3　six_attacks.csv、mechanism.csv、linear_six.csv、e3_pairs.csv\nE4—E7.2　e45_summary.csv、e67_totals.csv、e71_e72_totals.csv\nE8　e8_full05 下的 frozen.json、summary.csv、speakers.csv\nE9—E10　e9_pairs.csv、e10_details.csv、e10_summary.csv、e10_effects.csv')
h('相关工作与方法来源')
note('[1] SASV Challenge 2022. Official Baseline. github.com/sasv-challenge/SASVC2022_Baseline\n[2] Mak & Zhang. A New Two-Stage Scoring Normalization Approach to Speaker Verification.\n[3] Matějka et al. Analysis of Score Normalization in Multilingual Speaker Recognition. Interspeech 2017.\n[4] Wang et al. Revisiting and Improving Scoring Fusion for Spoofing-aware Speaker Verification Using Compositional Data Analysis. arXiv:2406.10836.')
note('文献链接和差异分析见 innovation/研究二创新性专项调研.md。本文保留候选方法定位，不主张首创。')
doc.save(name+'.docx')
Path(name+'.md').write_text('\n\n'.join(md),encoding='utf-8-sig')
