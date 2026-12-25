from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path
import csv
base=Path(__file__).resolve().parent
doc=Document()
section=doc.sections[0]
section.page_width=Inches(8.5);section.page_height=Inches(11)
section.top_margin=section.bottom_margin=section.left_margin=section.right_margin=Inches(1)
def elem(key,**attr):
    e=OxmlElement('w:'+key)
    for k,v in attr.items():e.set(qn('w:'+k),str(v))
    return e
for key,size in [('Normal',12),('Title',18),('Heading 1',15),('Heading 2',13)]:
    st=doc.styles[key]
    st.font.name='Times New Roman'
    st.font.size=Pt(size);st.font.bold=key!='Normal'
    st.font.color.rgb=RGBColor.from_string('000000')
    fonts=st._element.rPr.rFonts
    for k in list(fonts.attrib):
        if 'theme' in k.lower():del fonts.attrib[k]
    fonts.set(qn('w:eastAsia'),'宋体' if key=='Normal' else '微软雅黑')
    pf=st.paragraph_format;pf.line_spacing=1.1;pf.space_after=Pt(6)
    pf.space_before=Pt(0 if key in ('Normal','Title') else 10)
    for e in st.element.xpath('./w:pPr/w:pBdr'):e.getparent().remove(e)
def p(t):return doc.add_paragraph(t)
def h(t):return doc.add_heading(t,2)
def page(t):
    a=doc.add_heading(t,1)
    a.paragraph_format.page_break_before=True
    a.paragraph_format.space_before=Pt(0)
def note(t):
    a=doc.add_paragraph()
    r=a.add_run(t);r.font.size=Pt(10.5);r.font.color.rgb=RGBColor.from_string('384D60')
    a.paragraph_format.space_before=Pt(4)
def table(data,widths):
    t=doc.add_table(rows=len(data),cols=len(widths));t.autofit=False
    for col,w in zip(t.columns,widths):col.width=Inches(w)
    borders=elem('tblBorders')
    for side in ['top','bottom','insideH','insideV','left','right']:
        borders.append(elem(side,val='single',sz='4',color='D9D9D9'))
    t._tbl.tblPr.append(borders)
    for i,line in enumerate(data):
        if not i:t.rows[i]._tr.get_or_add_trPr().append(elem('tblHeader'))
        for j,(s,w) in enumerate(zip(line,widths)):
            c=t.cell(i,j);c.width=Inches(w)
            pr=c._tc.get_or_add_tcPr();pr.append(elem('vAlign',val='center'))
            if not i:pr.append(elem('shd',fill='E3ECF3'))
            a=c.paragraphs[0];a.alignment=2 if j else 0
            a.paragraph_format.space_after=Pt(3);a.paragraph_format.space_before=Pt(3)
            a.paragraph_format.line_spacing=1.0
            r=a.add_run(s);r.font.size=Pt(10.5);r.bold=i==0
def fig(path):
    a=doc.add_paragraph();a.alignment=1
    a.add_run().add_picture(str(base/path),width=Inches(6.43))
def read(path):
    with open(base/path,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def pct(v):return f'{float(v):.2f}%'
data=read('joint_epoch5/summary.csv')
main=[r for r in data if r['template']=='local' and r['rule'] in ('sv','matched')]
names=['仅核验身份','完整基线','留出 A06','等量六类']
doc.add_heading('指定说话人身份核验阶段报告',0)
note('研究内容二　第三版　ASVspoof 2019 LA 开发集　第 5 轮联合实验')
p('在相同的本人误拒率下，完整 RawNet2 与 ECAPA-TDNN 联合判决将伪造误接受率从 41.73% 降至 0.83%。与此同时，其他真人冒名通过率从 1.86% 升至 2.31%。两类误接受需要分别评价。')
h('等量训练对照揭示了什么')
p('留出组和等量六类组各用 21,580 条语音训练。等量组将 3,166 条其他伪造录音换成同一说话人的 A06 录音。替换后，联合系统少误接 237 次 A06，却多误接 1,539 次 A01 至 A05。')
table([['核验方案','其他真人','A01 至 A05','A06','全部伪造']]+[[name]+[pct(r[k+'_pct']) for k in ['nontarget','A01-A05','A06','spoof']] for r,name in zip(main,names)],[1.45,1.25,1.42,1.05,1.33])
note('表中为误接受率。四组均误拒 28/1,484 次本人试验（1.887%）。其他真人共 5,768 次，A01 至 A05 共 18,580 次，A06 共 3,716 次。后三行均同时核验身份与真实性。')
fig('joint_epoch5/matched.png')
h('研究判断')
p('三组中，完整基线的伪造误接受率最低。训练量相同时，A06 是否参与训练与该类误接受率密切相关，但其他方法的样本配额也随之改变。仅凭这次实验，无法把差异完全归因于训练方法的数量。')
page('一　注册录音怎样影响核验稳定性')
p('冻结 ECAPA-TDNN，用 10 人的 142 条录音建立注册模板。固定 7,252 次真人核验试验，每个固定条数抽取 100 组录音。每轮比较同一组录音的等权平均与一致性加权。全部注册仅有一种组合。')
h('增加注册条数比一致性加权更有效')
table([['注册条数','等权 EER','加权 EER','等权标准差','加权标准差']]+[['1','3.95%','—','2.430','—']]+[[v['n'] if v['n']!='all' else '全部',pct(v['eq_eer']),pct(v['wt_eer']),f"{float(v['eq_sd']):.3f}" if v['n']!='all' else '—',f"{float(v['wt_sd']):.3f}" if v['n']!='all' else '—'] for v in read('paired_results.csv') if v['n'] in ['3','5','11','all']],[1.15,1.26,1.26,1.41,1.42])
note('EER 为真人等错误率，标准差以百分点计。按每条录音与其余录音的平均余弦相似度计算 Softmax 权重。加权略微降低了跨组合波动，各条数的平均 EER 均未改善。')
h('单条注册时，使用整段录音能否减少误拒')
p('仅改变注册端，比较首段、三段平均与整段输入。首段取 4.04 秒，三段取首、中、尾相同长度的窗口。单条注册时，三种方法的平均 EER 分别为 3.95%、2.64% 和 2.64%。注册达到三条后，首段方法的平均 EER 最低。')
fig('window_results.png')
p('说话人 LA_0078 的两条录音单独注册时，首段误拒率达到 98.05% 和 87.66%，改用整段后分别降至 3.90% 和 2.60%。三段平均相对首段的 EER 降幅约 87% 集中在抽到这两条录音的 20 轮中。该分组为事后分析，仍需在更多说话人上验证。')
page('二　为什么留出组对 A06 的保护有限')
p('先用全部注册录音的原始向量均值核验身份。本人通过 1,456 次，其他真人通过 107 次。A06 有 360 次通过。固定身份门槛后再加真实性检测，可以直接观察两类模型的共同错误。')
h('固定身份门槛时，三个检测器拦下多少次')
table([['检测器','A06 单独漏检','共同放行','拦下原误接','本人误拒']]+[[name,str(leak),r['A06_errors'],str(360-int(r['A06_errors'])),r['target_errors']] for name,leak,r in zip(names[1:],[333,3311,504],[x for x in data if x['template']=='local' and x['rule']=='cm_eer'])],[1.35,1.46,1.18,1.32,1.19])
note('单位为次。身份阈值约 0.443028。按研究内容一的方法，用 2,548 条真人录音及 A01 至 A05 的检测得分确定各自的等错误点。此处各组本人误拒数不同。')
h('对齐本人误拒数后，为何会新增误接')
p('为保持 28 次本人误拒，对每个检测器重新搜索两项阈值。只用本人、其他真人和 A01 至 A05，选取其他真人与这五类伪造的合并误接受率两者均值最低的组合。A06 不参与阈值选择。')
table([['检测器','身份阈值','真实阈值','拦下','新增','最终误接']]+[[name,f"{float(r['sv_ge']):.6f}",f"{float(r['cm_cut']):.6f}",str(b),str(a),r['A06_errors']] for name,r,b,a in zip(names[1:],main[1:],[312,3,265],[8,42,67])],[1.25,1.22,1.22,.79,.79,1.23])
note('拦下和新增均相对原来的 360 次 A06 误接。判决使用未舍入阈值，两项得分均达到各自阈值才接受。')
p('留出组放宽身份门槛后新增 42 次误接，检测器只拦下原先通过的 3 次，因此最终有 399 次误接。等量组虽将 A06 误接降至 162 次，但仅 A04 就有 1,096 次误接，留出组为 8 次。')
h('结论边界与复核')
p('完整组训练 25,380 条。三组均取第 5 轮、随机种子 42。等量组 A01 至 A05 的检测 EER 从第 4 轮的 2.25% 升至第 5 轮的 6.72%。后续应预先固定选轮规则并重复训练。当前结果来自开发集，尚无独立评估集验证。')
note('数据依据为三组 dev_05.csv 与本地 dev_scores.csv。分组明细和全精度阈值见配套目录 joint_epoch5 中的 group_counts.csv 与 thresholds.json。')
doc.save(base/'研究内容二-阶段报告-第三版.docx')
