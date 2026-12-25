"""PyCharm 右键运行本文件即可。两个 RawNet2 各训练两轮，第 2 轮结束后打分。
只使用 LA train 的配对名单。--check 只跑小样本，不能作为实验结果。
"""
import argparse
import csv
import hashlib
import json
import random
import shutil
import time
import traceback
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
import yaml

import holdout_a06 as base

ROOT = Path("D:/Research/audio_deepfake_detection")
LISTS = ROOT / 'pilot_selection' / 'paired_train'
MODELS = ('omit_A05', 'omit_A02')
TAGS = ('A02', 'A05')
EPOCHS = 2
QUANTILES = (0.01, 0.02, 0.05)
STRENGTH = 0.5
MIN_SPEAKERS = 10
MIN_DELTA = 0.05
MIN_FRACTION = 0.10


def require(condition, message):
    if not condition:
        raise ValueError(message)


def save_csv(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding='utf8')


def read_lists():
    meta = json.loads((LISTS / 'summary.json').read_text(encoding='utf8'))
    valid = {r[1]: r for r in base.protocol('train', False) if r[3] != 'A06'}
    data = {}
    for name in (*MODELS, 'reference', 'score_A02_A05'):
        raw = (LISTS / (name + '.txt')).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == meta[name]['sha256'], name + ' 名单校验值不匹配')
        rows = [s.split() for s in raw.decode('ascii').splitlines()]
        require(all(len(r) == 5 and valid.get(r[1]) == r for r in rows), name + ' 含非计划训练样本')
        require(len({r[1] for r in rows}) == len(rows), name + ' 有重复录音')
        data[name] = rows

    a, b = (data[name] for name in MODELS)
    ref, test = data['reference'], data['score_A02_A05']
    require(len(a) == len(b) == 17380 and len(ref) == 400 and len(test) == 7600, '名单数量不符')
    require(len({r[0] for r in ref}) == 20 and set(Counter(r[0] for r in ref).values()) == {20}
            and all(r[3] == '-' for r in ref), '真人参照必须为每人20条')
    ref_ids = {r[1] for r in ref}
    for name, rows in zip(MODELS, (a, b)):
        omit = name[-3:]
        expected = {u for u, r in valid.items() if u not in ref_ids and r[3] != omit}
        require({r[1] for r in rows} == expected, name + ' 存在缺失或参照泄漏')
    require(all(x == y or (x[0] == y[0] and x[3] == 'A02' and y[3] == 'A05')
                for x, y in zip(a, b)), '两个模型的说话人或样本位置不匹配')
    require({r[1] for r in test} == {u for u, r in valid.items() if r[3] in TAGS}, '交叉评分名单错误')
    return data, list(valid.values())


def smoke_subset(data):
    # 每名说话人每种伪造取两条；被标记为已见的录音也必须在小样本中真正训练过。
    a, b = (data[name] for name in MODELS)
    counts = Counter()
    for_pair = []
    for i, row in enumerate(a):
        key = (row[0], row[3])
        if counts[key] < (2 if row[3] == 'A02' else 1):
            for_pair.append(i)
            counts[key] += 1
    aa, bb = [[rows[i] for i in for_pair] for rows in (a, b)]
    ref = list({r[0]: r for r in data['reference']}.values())
    test = [r for r in aa + bb if r[3] in TAGS]
    return dict(omit_A05=aa, omit_A02=bb, reference=ref, score_A02_A05=test)


def initial_hash(net):
    digest = hashlib.sha256()
    for name, t in net.state_dict().items():
        digest.update(name.encode())
        digest.update(t.detach().cpu().numpy().tobytes())
    return digest.hexdigest()


def train_and_score(name, train, scoring, out, log, expected_hash):
    random.seed(base.SEED)
    np.random.seed(base.SEED)
    torch.manual_seed(base.SEED)
    cfg = yaml.safe_load(base.CONFIG.read_text(encoding='utf8'))['model']
    net = base.RawNet(cfg, base.DEVICE).to(base.DEVICE)
    signature = initial_hash(net)
    if expected_hash:
        require(signature == expected_hash, '初始化权重不一致')
    optimizer = torch.optim.Adam(net.parameters(), lr=base.LR, weight_decay=base.WEIGHT_DECAY)
    loss_fn = torch.nn.CrossEntropyLoss(weight=torch.tensor(base.WEIGHTS, device=base.DEVICE))
    # 使用独立的相同随机序列，保证甲乙每批次的说话人和真假标签相同。
    rng = random.Random(base.SEED)
    order = list(train)
    for epoch in range(1, EPOCHS + 1):
        net.train()
        rng.shuffle(order)
        losses = []
        for i, (x, y) in enumerate(base.batches(order, 'train'), 1):
            optimizer.zero_grad()
            loss = loss_fn(net(x, y), y)
            if not torch.isfinite(loss):
                raise ArithmeticError(f'{name} loss 非有限值')
            loss.backward()
            optimizer.step()
            losses.append(loss.item())
            done = min(i * base.BATCH, len(order))
            if i == 1 or i % 200 == 0 or done == len(order):
                log(f'{name} epoch={epoch}/{EPOCHS} train={done}/{len(order)} '
                    f'loss(last 200)={np.mean(losses[-200:]):.5f}')
        torch.save(net.state_dict(), out / f'{name}_epoch_{epoch:02}.pth')
        with (out / 'metrics.csv').open('a', encoding='utf8', newline='') as f:
            csv.writer(f).writerow([name, epoch, len(order), len(losses), np.mean(losses)])
        log(f'{name} epoch={epoch} mean_loss={np.mean(losses):.6f} 权重已保存')

    net.eval()
    values = []
    with torch.inference_mode():
        for x, _ in base.batches(scoring, 'train'):
            logits = net(x)  # 原模型 is_test=True 会做 softmax，这里使用原始分数差。
            values.extend((logits[:, 1] - logits[:, 0]).cpu().tolist())
            if len(values) % 800 == 0 or len(values) == len(scoring):
                log(f'{name} scoring={len(values)}/{len(scoring)}')
    require(len(values) == len(scoring) and np.isfinite(values).all(), '评分异常')
    save_csv(out / f'{name}_scores.csv',
             [dict(id=r[1], speaker=r[0], method=r[3], real_logit_minus_spoof=v)
              for r, v in zip(scoring, values)])
    return signature, np.asarray(values, dtype=float)


def analyze(data, full, scores, out, check):
    nref = len(data['reference'])
    test = data['score_A02_A05']
    sp = np.array([r[0] for r in test])
    tags = np.array([r[3] for r in test])
    levels, cuts = {}, {}
    for name in MODELS:
        z = scores[name]
        require(len(z) == nref + len(test) and np.isfinite(z).all(), '分数不完整')
        q = np.quantile(z[:nref], QUANTILES)
        cuts[name] = q.tolist()
        levels[name] = (z[nref:, None] > q).sum(axis=1)
    save_json(out / 'reference_thresholds.json', cuts)
    seen = np.where(tags == 'A02', levels['omit_A05'], levels['omit_A02'])
    unseen = np.where(tags == 'A02', levels['omit_A02'], levels['omit_A05'])
    difficulty = np.stack([seen, unseen], axis=1) / len(QUANTILES)
    weights = np.ones_like(difficulty)
    by_speaker, summary = [], []
    for tag in TAGS:
        m = tags == tag
        varied = 0
        for speaker in sorted(set(sp[m])):
            idx = m & (sp == speaker)
            h = difficulty[idx]
            weights[idx] += STRENGTH * (h - h.mean(axis=0))
            require(np.allclose(weights[idx].mean(axis=0), 1), '乘数组内均值异常')
            levels_used = len(np.unique(unseen[idx]))
            varied += int(levels_used >= 2)
            by_speaker.append(dict(method=tag, speaker=speaker, n=int(idx.sum()),
                                  unseen_levels=levels_used, mean_seen_h=h[:, 0].mean(),
                                  mean_unseen_h=h[:, 1].mean()))
        delta = np.abs(weights[m, 1] - weights[m, 0])
        changed = int((delta >= MIN_DELTA - 1e-12).sum())
        total = int(m.sum())
        fraction = changed / total
        if not check:
            require(len(set(sp[m])) == 20 and total == 3800, '交叉评分分组数量错误')
        passed = varied >= MIN_SPEAKERS and fraction >= MIN_FRACTION
        summary.append(dict(method=tag, n=total, varied_speakers=varied,
                            changed_count=changed, changed_pct=100*fraction,
                            mean_abs_delta=delta.mean(), seen_h=difficulty[m, 0].mean(),
                            unseen_h=difficulty[m, 1].mean(),
                            decision='CHECK' if check else ('PASS' if passed else 'STOP')))
    require(np.all((weights >= 0.5) & (weights <= 1.5)), '权重超出预定范围')
    save_csv(out / 'by_speaker.csv', by_speaker)
    save_csv(out / 'summary.csv', summary)
    idx = {r[1]: i for i, r in enumerate(test)}
    table = []
    for r in (test if check else full):
        i = idx.get(r[1])
        require((i is not None) == (r[3] in TAGS), '权重匹配错误')
        table.append(dict(id=r[1], speaker=r[0], method=r[3],
                          seen_h='' if i is None else difficulty[i, 0],
                          unseen_h='' if i is None else difficulty[i, 1],
                          weight_B=1 if i is None else weights[i, 0],
                          weight_C=1 if i is None else weights[i, 1]))
    save_csv(out / 'sample_weights.csv', table)
    return summary

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='仅运行小样本检查')
    check = parser.parse_args().check
    kind = 'aux_pair_check' if check else 'aux_pair'
    out = ROOT / 'baseline_runs' / (kind + datetime.now().strftime('_%Y%m%d_%H%M%S_%f'))
    out.mkdir(parents=True)
    start = time.monotonic()

    def log(msg):
        line = f'[{time.monotonic()-start:.0f}s] {msg}'
        print(line, flush=True)
        with (out / 'log.txt').open('a', encoding='utf8') as f:
            print(line, file=f)

    log(f'Results: {out}')
    try:
        data, full = read_lists()
        if check:
            data = smoke_subset(data)
        scoring = data['reference'] + data['score_A02_A05']
        log(f'{kind}  device={base.DEVICE}  train={len(data[MODELS[0]])} per model  '
            f'epochs={EPOCHS} each  reference={len(data["reference"])}  score={len(data["score_A02_A05"])}')
        if not check and base.DEVICE != 'cuda':
            log('当前解释器未启用 CUDA，将使用 CPU，训练可能很慢。')
        cfg = dict(mode=kind, seed=base.SEED, epochs=EPOCHS, batch=base.BATCH, lr=base.LR,
                   weight_decay=base.WEIGHT_DECAY, class_weights=base.WEIGHTS, samples=base.LENGTH,
                   optimizer='Adam', torch=str(torch.__version__), device=base.DEVICE,
                   train_counts={k:dict(Counter(r[3] for r in data[k])) for k in data},
                   quantiles=QUANTILES, strength=STRENGTH, min_speakers=MIN_SPEAKERS,
                   min_delta=MIN_DELTA, min_fraction=MIN_FRACTION, init_sha256={})
        save_json(out / 'run.json', cfg)
        for src in [Path(__file__), Path(base.__file__), base.PROJECT/'model.py', base.CONFIG]:
            shutil.copy2(src, out)
        for name, rows in data.items():
            (out / (name + '.txt')).write_text(''.join(' '.join(r)+'\n' for r in rows), encoding='ascii')
        (out / 'metrics.csv').write_text('model,epoch,train_n,steps,mean_loss\n', encoding='utf8')
        signature, scores = None, {}
        for num, name in enumerate(MODELS, 1):
            log(f'模型 {num}/2  {name}  从头训练，排除 {name[-3:]} 和 A06')
            signature, scores[name] = train_and_score(name, data[name], scoring, out, log, signature)
            cfg['init_sha256'][name] = signature
            save_json(out / 'run.json', cfg)

        summary = analyze(data, full, scores, out, check)
        report = []
        for r in summary:
            report.append(f"{r['method']}  出现多档难度的说话人 {r['varied_speakers']}/20，"
                          f"权重差至少 0.05 的录音 {r['changed_count']}/{r['n']} "
                          f"({r['changed_pct']:.2f}%)  {r['decision']}")
        if check:
            report.append('CHECK  小样本流程检查完成，不作可行性判断。')
        elif all(r['decision']=='PASS' for r in summary):
            report.append('PASS  两种方法均通过初筛，可进入主模型加权对照。检测性能是否提升仍需验证。')
        else:
            report.append('STOP  未同时通过两项初筛，请先检查样本难度是否过于集中，暂缓主模型扩训。')
        (out / 'conclusion.txt').write_text('\n'.join(report)+'\n', encoding='utf-8-sig')
        for line in report:
            log(line)
        log(f'Done. {out}')
    except Exception:
        log(traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
