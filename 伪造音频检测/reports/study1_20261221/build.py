from pathlib import Path
import csv,shutil
from docx import Document
from docx.shared import Pt,Inches,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
root=Path('D:/Research/audio_deepfake_detection/baseline_runs')
def folder(s):
    paths=list(root.glob(s+'*'))
    assert len(paths)==1,paths
    return paths[0]
def data(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def fmt(v,n=2):return f'{float(v):.{n}f}'
F=folder('full_20261218_192605')
H=[folder(f'holdout_A0{i}_2026') for i in range(1,7)]
K,U,W,S,V,L,P,D,E,T=[folder(s+'_2026') for s in ['control_6','aux_pair','weighted_BC','weighted_selection','feature_ac','layers_ac','probe_d0','fusion_d01_d02','fusion_d03','fusion_d04']]
doc=Document()
sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.left_margin=sec.right_margin=sec.top_margin=sec.bottom_margin=Inches(1)
for name,size in [('Normal',12),('Title',18),('Heading 1',16),('Heading 2',13)]:
    st=doc.styles[name];st.font.name='Times New Roman';st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0)
    fonts=st.element.get_or_add_rPr().rFonts
    for k in list(fonts.attrib):
        if 'theme' in k.lower(): del fonts.attrib[k]
    fonts.set(qn('w:eastAsia'),'宋体' if name=='Normal' else '微软雅黑')
    pf=st.paragraph_format;pf.space_before=Pt(7 if name=='Heading 2' else 0);pf.space_after=Pt(6);pf.line_spacing=1.1
def small(p,t):
    r=p.add_run(t);r.font.size=Pt(9.5);r.font.color.rgb=RGBColor.from_string('415569')
small(sec.header.paragraphs[0],'研究内容一     /     伪造语音检测                                     RawNet2     ASVspoof 2019 LA')
ft=sec.footer.paragraphs[0];ft.alignment=1
small(ft,'开发集实验报告      2026.12.21          ')
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');ft._p.append(field)
def page(title):
    p=doc.add_heading(title,1);p.paragraph_format.page_break_before=True
def h(t):doc.add_heading(t,2)
def p(t):doc.add_paragraph(t)
def note(t):small(doc.add_paragraph(),t)
def table(header,rows,widths=None,left=1):
    header=header.split();t=doc.add_table(rows=0,cols=len(header));t.autofit=False
    if not widths:widths=[1]*len(header)
    for col,w in zip(t.columns,widths):col.width=Inches(6.48*w/sum(widths))
    for j,row in enumerate([header]+rows):
        assert len(row)==len(header)
        tr=t.add_row()
        if not j:tr._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
        for i,(c,v) in enumerate(zip(tr.cells,row)):
            c.width=t.columns[i].width
            shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'234664' if not j else ('EAF1F6' if j%2 else 'F5F7F9'));c._tc.get_or_add_tcPr().append(shade)
            a=c.paragraphs[0];a.alignment=0 if i<left else 2
            pf=a.paragraph_format;pf.space_before=Pt(2);pf.space_after=Pt(2);pf.line_spacing=1
            r=a.add_run(str(v).replace("_EER"," EER"));r.font.size=Pt(10);r.bold=not j
            if not j:r.font.color.rgb=RGBColor(255,255,255)
    note('')
def pic(path,width):
    a=doc.add_paragraph();a.alignment=1;a.add_run().add_picture(str(path),width=Inches(width))
for el in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr'): el.getparent().remove(el)
doc.add_heading('研究内容一　伪造语音检测实验报告',0)
p('基于 RawNet2 的未知攻击泛化与局部、时序特征融合')
note('实验日期　2026 年 12 月 18—21 日　　数据范围　ASVspoof 2019 LA 训练集与开发集')
h('核心结论')
p('在相同的 21,580 条训练预算下，覆盖六种攻击时 A06 的等错误率为 9.42%，去掉 A06 后升至 39.40%。这表明训练样本总量不足以解释性能差距，训练中覆盖了哪些生成方法同样重要。')
p('在留出 A06 的原始模型上，逐条调整局部与时序分支的权重，在误拒 50 条真实录音时检出 573 条伪造语音。相较学习固定权重，净增 27 条，但 A06 等错误率略升。现有证据支持在部分阈值下改善漏检，尚未证实整体泛化能力提高。')
h('关键对照　同一批 3,716 条 A06 录音')
table('方案 已见EER A06_EER 漏检率 检出数',[
['原始 RawNet2','1.9607','39.4003','89.1012','405'],
['分数等权平均','1.1369','37.3708','87.1098','479'],
['学习固定权重','1.0161','37.5962','85.3068','546'],
['逐条自适应融合','0.9804','37.7554','84.5802','573']],[2,1,1,1,.8])
note('前三项指标单位为 %，越低越好。后三行使用 D0.3 同一分折方案。原始模型与融合模型还存在分类器差异，不能把多检出的 168 条全部归因于自适应权重。')
h('研究判断')
p('优先保留原始训练方式和双分支分数融合。已见攻击难度加权暂缓扩大实验。当前自适应方案仍漏检 3,143 条 A06，占 84.58%，尚不适合据此宣称满足实际应用要求。')
note('阅读指引　第 2—3 页为实验协议及基线，第 4—7 页为加权、特征与融合对照，第 8—10 页为自适应方法及误差分析，第 11 页列出后续验证方案和数据来源。')
page('01　研究问题与评价协议')
h('从真实语音与合成语音的区分，到未见方法的泛化')
p('真假检测系统可能利用训练中反复出现的生成痕迹完成分类。当生成方法发生变化时，这些线索可能失效。本研究依次检验训练数据覆盖、样本加权和不同网络层的信息如何影响检测结果。任务只判断录音真伪，不判断说话人是否为指定对象。')
table('数据范围 真实 伪造 合计 用途',[
['完整训练集','2,580','22,800','25,380','六类全量基线'],
['单类留出训练','2,580','19,000','21,580','每次去掉一类'],
['等量六类训练','2,580','19,000','21,580','保持攻击覆盖'],
['开发集已见部分','2,548','18,580','21,128','以留出 A06 为例'],
['完整开发集','2,548','22,296','24,844','含 3,716 条 A06']],[1.55,.7,.8,.8,1.65],1)
h('模型与训练设置')
p('原始波形为 16 kHz 单声道，每条取 64,600 个采样点，约 4.04 秒。长录音截断，短录音循环补齐。RawNet2 经 Sinc 卷积、六个残差块、GRU 和全连接层输出真实语音得分，分数越高越倾向判真。')
p('主模型从随机初始化训练 5 轮，种子 42，批量 4。Adam 学习率与权重衰减均为 0.0001，加权交叉熵的伪造、真实类别权重分别为 1、9。训练使用 CUDA。辅助模型单独训练 2 轮。')
h('怎样读懂报告里的指标')
p('EER（等错误率）取真实语音误拒率和伪造语音漏检率最接近时两者的均值。已见 EER 只比较真实语音和已见攻击，A06 EER 单独比较真实语音和 A06。混合开发集 EER 不能用各攻击 EER 简单平均得到。')
p('固定误拒 50 条时，各方法取第 50 小的真实分数作为阈值，分数不高于阈值即判伪。误拒率为 50 / 2,548 ≈ 1.962%。漏检率为被判真的 A06 条数除以 3,716。该指标对应一个特定工作点，可能与 EER 的方法排名不同。')
note('所有结果均来自开发集。留出指目标攻击不用于这一组的训练，开发集上已多次查看 A06 结果，不能将其作为独立盲测。')
page('02　完整训练、六类留出与等量对照')
h('完整训练的五轮变化')
full=data(F/'metrics.csv')
table('轮次 平均损失 开发集EER A05_EER A06_EER',[[r['epoch'],fmt(r['train_loss'],5),*[fmt(r[k+'_EER_percent'],4) for k in ('dev','A05','A06')]] for r in full])
p('平均训练损失持续下降，第 3 轮开发集 EER 短暂回升。第 5 轮混合 EER 最低，为 2.0806%。损失用于优化参数，判断检测性能仍需看独立于训练样本的评分结果。')
h('逐一去掉一种攻击后，哪些攻击最难识别？')
rows=[]
for i,path in enumerate(H,1):
    r=data(path/'metrics.csv')[-1];tag=f'A0{i}'
    rows.append([tag,fmt(full[-1][tag+'_EER_percent']),fmt(r['known_EER_percent']),fmt(r[tag+'_EER_percent']),fmt(r['known_FRR_percent']),fmt(r[tag+'_FAR_percent']),fmt(r['dev_EER_percent'])])
table('攻击 全量EER 已见EER 留出EER 误拒率 漏检率 混合EER',rows,[.7,1,1,1,.8,.8,1])
note('单位均为 %。全量 EER 为该攻击参与训练时的分攻击结果。其余列来自各自的第 5 轮留出模型。误拒率和漏检率使用各模型已见 EER 阈值，误拒预算不同。')
p('A01 留出后仍易识别。A05 和 A06 的留出 EER 分别为 35.63% 和 39.40%，而 A04 在已见阈值下漏检 62.30%。一种攻击的结果无法代表所有未见方法。')
h('排查样本总量这一因素')
p('从六种攻击中各保留 3,166 或 3,167 条，合计 19,000 条伪造语音。等量六类模型的 A06 EER 为 9.4189%，混合 EER 为 7.1814%。与同量留出 A06 的 39.4003% 相差 29.98 个百分点。')
note('等量对照的漏检率为 13.56%，真实误拒率为 6.71%，不能直接与固定误拒 50 条的漏检率对比。各类样本组成和抽样也发生了变化。')
page('03　训练样本加权与轮次敏感性')
h('辅助模型如何产生权重')
p('在外层留出 A06 的条件下，两个辅助模型再分别排除 A02 或 A05，各用 17,380 条语音训练 2 轮。另取 400 条真实语音作参考，用 1%、2%、5% 分位数划分难度，对 7,600 条 A02、A05 录音评分。')
p('A 组沿用原始类别权重。B 组使用见过对应攻击的辅助模型评分，C 组使用未见过该攻击的模型评分。仅调整 A02、A05。按说话人和攻击分组，乘数为 1 + 0.5 ×（难度 − 组内平均难度），保持组均值为 1。')
table('攻击 出现多档难度的说话人 权重差至少0.05 占比',[
['A02','18 / 20','2,073 / 3,800','54.55%'],['A05','20 / 20','3,448 / 3,800','90.74%']],[.7,2.3,1.7,.8])
p('辅助模型能区分样本难度。这个结果只说明两套权重有差异，是否改善未知攻击检测还需要主模型对照。')
h('固定第 5 轮与按最低已见 EER 选择轮次')
sel=data(S/'comparison.csv')
table('选择 组别 轮次 已见EER A06_EER 漏检率 分人漏检 分人误拒',[
['固定' if r['mode']=='fixed' else '择优',r['group'],r['epoch'],*[fmt(r[k],3) for k in ('known_eer','eer','far50','far','frr')]] for r in sel],[.65,.55,.55,1,1,.85,1,1])
note('单位为 %。漏检率列固定误拒 50 条。最后两列为另行按说话人校准的配对结果，误拒水平不同。择优仅依据已见 EER。')
p('固定第 5 轮时，C 组的 A06 EER 比 B 组低 1.07 个百分点，却比 A 组高 5.14 个百分点。选择已见 EER 最低轮次后，C 组的 A06 EER 虽低于另两组，固定误拒条件下却漏检 98.14%。')
p('加权方法没有稳定超过原始基线。保留 A、C 的第 5 轮权重用于特征诊断，后续优先研究 A 组。不能根据 A06 表现重新选择最佳轮次并把它当成盲测结果。')
page('04　特征空间与说话人差异')
p('按固定种子抽取 10 名说话人，每人每类 40 条，覆盖真实语音和 A01 至 A06，共 2,800 条。A、C 对同一批录音提取分类前 1,024 维特征，复算分数与原记录最大差值均为 0。')
pic(V/'real_vs_A06.png',4.75)
note('图 1　真实语音与 A06 的二维投影。A、C 的 PCA 前两维分别解释 99.89% 和 99.86% 的方差。各投影独立拟合，不能直接比较坐标位置或把视觉重叠当作错误率。')
stats=data(V/'summary.csv')
table('模型 A01 A02 A03 A04 A05 A06',[[m]+[fmt(r['real_neighbor_pct'],3) for r in stats if r['model']==m] for m in 'AC'])
p('表中为跨说话人真实近邻占比（%）。对每条伪造录音，在其他说话人的真实与同类伪造录音中按原始空间欧氏距离找最近 10 条。A06 的近邻中真实录音占比远高于已见攻击。该指标不等于漏检率。')
p('A06 同类录音近邻中，同说话人占比从 A 组 14.73% 降至 C 组 10.30%。但真实近邻占比从 41.15% 升至 46.85%。单独降低同说话人聚集程度，不能证明真假区分能力改善。')
page('05　逐层定位与冻结特征分类')
h('卷积层到时序层的 A06 真实近邻占比')
rs=data(L/'summary.csv')
ls=[r for r in rs if r['attack']=='A06' and r['group']=='all']
table('提取位置 A组% C组% 总差值 四人差值 六人差值',[[r['layer'],fmt(r['real_neighbor_pct_A']),fmt(r['real_neighbor_pct_C']),*[fmt(next(q['real_neighbor_pct_delta_pp'] for q in rs if q['layer']==r['layer'] and q['group']==g and q['attack']=='A06')) for g in ('all','four','six')]] for r in ls],[1.35,1,1,1,1,1])
note('差值为 C 减 A，单位为百分点。四人为 LA_0070、0071、0073、0076，其余六人另列。分组来自观察后的探索，每人 A06 总量也分别为 308 和 414 条，不能直接归因为身份。')
p('C 组在 Block5 的真实近邻占比较低，GRU 末状态却更高。卷积层取时间均值和标准差，GRU 取最后隐藏状态，表示方法不同。仅靠该差值无法判断 GRU 是否损失了信息。')
h('D0　冻结主模型，仅训练线性分类器')
p('使用 21,580 条训练录音拟合特征标准化和类别平衡逻辑回归（C = 1）。比较 Block5、GRU 及特征拼接。开发集采用相同 50 条误拒预算。')
probe=data(P/'summary.csv')
names={'original':'原始分类器','block5':'Block5','gru':'GRU','fusion':'特征拼接','mean_z':'等权平均','min_z':'取较小值','constant':'学习固定权重','adaptive':'自适应'}
table('方案 A已见 A留出 A漏检 C已见 C留出 C漏检',[[names[k]]+[fmt(r[v]) for r in probe if r['head']==k for v in ('known_EER','A06_EER','FAR50')] for k in ('original','block5','gru','fusion')],[1.4,1,1,1,1,1,1])
note('已见、留出均为 EER，单位 %。A 组拼接后已见 EER 降低，但 A06 漏检率升至 91.25%。A 组 GRU 的留出 EER 较低，Block5 的固定误拒漏检率较低。')
page('06　双分支互补与固定分数融合')
h('D0.1　两个分支检出的是同一批录音吗？')
table('模型与样本 同时拒绝 仅卷积 仅时序 均未拒绝 并集',[[r['model']+' '+{'A06':'A06','known':'已见','real':'真实'}[r['subset']],*[r[k] for k in ['both','block_only','gru_only','neither','union']]] for r in data(D/'overlap.csv') if r['speaker']=='ALL'],[1.25,1.2,1,1,1.2,.9])
p('对伪造录音，拒绝代表正确检出。对真实录音，拒绝代表误拒。A 组两个分支各误拒 50 条，独有检出合计 295 条。但如果任一分支拒绝就拒绝，误拒会增至 75 条。因此并集的 626 条不能作为固定误拒 50 条下的成绩。')
h('D0.2　分数级融合与直接拼接的比较')
p('分别用开发集真实录音的均值和标准差对两路真实分数做 Z 标准化。比较两路平均与取较小值，再分别确定误拒 50 条的阈值。此处使用整批真实录音，后续 D0.3 改为分折标准化。')
d2=data(D/'summary.csv')
table('方案 A已见 A留出 A漏检 A检出 C留出 C漏检',[[names[k]]+[fmt(a[v]) for v in ('known_EER','A06_EER','FAR50')]+[a['hits']]+[fmt(c[v]) for v in ('A06_EER','FAR50')] for k in names for a in d2 for c in d2 if a['model']=='A' and c['model']=='C' and a['head']==c['head']==k],[1.5,1,1,1,.85,1,1])
note('除检出数外均为 %。A 组平均融合检出 544 条，相比原始分类器多 139 条。10 名有 A06 录音的说话人中，9 人检出数增加、1 人不变。各人误拒数量并未固定。')
p('C 组等权平均的 A06 漏检率为 94.78%，高于单独 Block5 的 92.33%。互补性只说明两个分支给出了部分不同的判别结果，融合效果依赖分数分布和阈值。')
page('07　D0.3　按说话人分折的自适应融合')
h('固定主模型和线性分类器，只学习分数融合')
p('开发集含 20 名说话人。按编号排序后分 5 折，每折留出 2 名有伪造录音和 2 名仅有真实录音的说话人。其余 4 折提供真实分数的均值、标准差，并用真实语音与 A01 至 A05 拟合融合参数。A06 始终排除在拟合之外。')
p('以 b 和 g 表示标准化后的 Block5 与 GRU 真实分数。融合得分为 s = αb + (1 − α)g。平均融合取 α = 0.5。学习固定权重时，每折只学习一个常数。自适应时，α 由下列输入经线性变换和 Sigmoid 函数得到。')
p('输入向量为 [1, tanh((b + g)/4), tanh((b − g)/2), tanh(|b − g|/2)]，分别表示截距、整体得分、有方向的分支差异和差异大小。拟合使用类别平衡的逻辑损失与 L2 正则项，正斜率和偏置仅用于拟合，最终比较融合分数 s。')
table('模型 融合方式 已见EER A06_EER 漏检率 检出数',[[r['model'],names[r['head']],*[fmt(r[k],4) for k in ('known_EER','A06_EER','FAR50')],r['hits']] for r in data(E/'summary.csv')],[.65,1.6,1.1,1.1,1,.8],2)
note('各折留出分数合并后汇总，前三项性能指标单位为 %。误拒 50 条是合并后的描述性工作点，阈值来自整批真实分数，未对部署阈值进行独立验证。')
p('A 组自适应比学习固定权重少漏检 27 条，漏检率下降 0.727 个百分点，A06 EER 却增加 0.159 个百分点。C 组自适应只检出 215 条，低于单独 Block5 的 284 条。')
p('D0.2 与本页平均融合分别检出 544 条和 479 条。两者标准化范围不同，跨折得分排序可能变化。评价自适应机制时，应以本页固定权重的 546 条作对照。')
page('08　D0.4　误拒预算改变时的检测表现')
pic(T/'diagnostics.png',6.2)
note('图 2　左图为真实误拒率与 A06 漏检率，横轴取对数。右图为不同录音类别的 Block5 权重分布。上行为 A 组，下行为 C 组。各行使用已有分数，不重新拟合。')
pts=data(T/'operating_points.csv')
pairs=data(T/'paired_changes.csv')
def point(m,n,k):return next(q for q in pts if q['model']==m and q['FR_count']==n and q['head']==k)
table('误拒数 误拒率 等权平均 固定权重 自适应 新增 损失 净增',[[n,fmt(point('A',n,'adaptive')['FRR_pct'],3),*[fmt(point('A',n,k)['A06_miss_pct'],3) for k in ('mean_z','constant','adaptive')],r['gained'],r['lost'],r['net']] for r in pairs if r['model']=='A' and r['reference']=='constant' for n in [r['FR_count']]],[.8,.9,1.1,1.1,1,.65,.65,.65])
note('表中为 A 组。误拒率及三种方案的漏检率单位为 %。新增和损失按同一录音配对统计，参照为学习固定权重。')
p('A 组自适应在 7 个工作点中的 5 个少漏检，在误拒 13 和 25 条时分别少检出 23 和 7 条。同批录音的阈值变化不能当成 7 次独立重复。C 组仅 3 个工作点优于固定权重，7 个工作点均未超过单独 Block5。')
page('09　权重解释与逐说话人误差')
table('模型 样本类型 均值 第10百分位 中位数 第90百分位',[[r['model'],{'real':'真实','known':'已见伪造','A06':'A06'}[r['group']],*[fmt(r[k],4) for k in ('mean','p10','median','p90')]] for r in data(T/'weights.csv') if r['group'] in ('real','known','A06')],[.6,1.1,.8,1.2,.9,1.2],2)
p('表中为 Block5 权重，GRU 权重等于 1 减去该值。A 组 A06 的权重分布与已见攻击有较多重叠。C 组在已见攻击上的平均权重为 0.6246，在 A06 上降至 0.4290。分布差异提示融合规则可能受数据变化影响，不能证明具体因果关系。')
h('A 组误拒 50 条时，哪些说话人受益？')
sp=data(E/'speakers.csv')
rows=[]
for a in sp:
    if a['model']!='A' or a['head']!='adaptive' or not int(a['n_A06']):continue
    b=next(r for r in sp if r['model']=='A' and r['head']=='constant' and r['speaker']==a['speaker'])
    rows.append([a['speaker'],a['n_A06'],b['hits'],a['hits'],int(a['hits'])-int(b['hits']),b['false_rejects'],a['false_rejects']])
table('说话人 A06数 固定检出 自适应检出 净增 固定误拒 自适应误拒',rows,[1.1,.8,1,1.25,.6,1,1.25])
note('表格仅列有 A06 的 10 人。另 10 人只有真实录音，也计入总误拒。7 人检出增加、1 人持平、2 人减少。固定和自适应各误拒 50 条，其中有 3 条发生替换。')
p('新增检出的 43 条中，Block5 平均权重为 0.6013，损失的 16 条为 0.7031。两组样本较少，不能据此设定权重上限。权重改变和阈值改变均可能影响单条录音的判决。')
page('10　研究结论、验证计划与复核入口')
h('开题报告可采用的阶段性结论')
p('在 ASVspoof 2019 LA 开发集上，RawNet2 对留出攻击的检测表现随攻击类型而变化。局部卷积特征和时序特征具有部分互补性。按说话人分折的自适应分数融合在部分误拒预算下减少了 A06 漏检，但未同时降低 A06 EER。后续研究将检验这种收益能否推广到其他攻击和独立数据。')
h('后续验证的优先顺序')
p('1. 预先固定主要指标、误拒预算和模型选择规则。以同分折固定权重为主要对照，同时报告两个单分支、等权平均和原始模型。保留不利结果，按说话人报告配对差异及不确定性。')
p('2. 复用六种攻击的原始留出模型，分别训练对应的线性分类器。每次只用其余五类攻击学习融合，优先检验 A05 和 A04。已有六类留出成绩只覆盖基线。')
p('3. 增加随机种子并独立划分校准数据，报告均值和波动。冻结方案后使用独立评估集或跨库数据验证。对照相关文献后再界定学术创新性。')
h('原始记录索引')
note('根目录　D:/Research/audio_deepfake_detection/baseline_runs/　　完整目录名见随附清单 sources.csv。')
table('实验 运行目录前缀 核心记录',[
['基线与留出','full、holdout_A01 至 A06、control_6','metrics.csv、run.json'],
['加权与选轮','aux_pair、weighted_BC、weighted_selection','summary.csv、comparison.csv'],
['特征诊断','feature_ac、layers_ac','neighbors.csv、quality.csv'],
['冻结分类','probe_d0','summary.csv、分数文件'],
['互补与融合','fusion_d01_d02、fusion_d03','overlap.csv、speakers.csv'],
['误差分析','fusion_d04','paired_changes.csv、weights.csv']],[1.05,2.85,2.15],3)
note('本报告只整理已完成实验。未重新训练模型，未对独立测试集评分，未将指定说话人身份核验指标混入真假检测。')
doc.save('RawNet2_report.docx')
with open('sources.csv','w',encoding='utf-8-sig',newline='') as stream:
    w=csv.writer(stream);w.writerow(['run','directory','records'])
    for path in [F,*H,K,U,W,S,V,L,P,D,E,T]:
        w.writerow([path.name,str(path),', '.join(x.name for x in path.iterdir() if x.suffix in ['.json','.png','.csv','.py'])])


