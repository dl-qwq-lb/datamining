import pyfpgrowth
import time
import matplotlib.pyplot as plt
from collections import defaultdict

# ------------------------------------------------------------------
# 读取你给出的 dblp 样例格式（一行 = 一篇论文作者列表）
# ------------------------------------------------------------------
def load_transactions(path):
    transactions = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            authors = [a.strip() for a in line.strip().split(',') if a.strip() != '?']
            if authors:
                transactions.append(list(set(authors)))   # 去重
    print(f"载入 {len(transactions)} 条论文记录")
    return transactions

# ------------------------------------------------------------------
# FP-Growth 高速挖掘（顺序无关）
# ------------------------------------------------------------------
def fp_mine(transactions, min_support=0.01, min_confidence=0.5, max_k=None):
    total = len(transactions)
    min_count = int(min_support * total)

    t0 = time.time()
    # ① 频繁项集（返回 dict{frozenset: count}）
    itemsets = pyfpgrowth.find_frequent_patterns(transactions, min_count)
    if max_k:
        itemsets = {k: v for k, v in itemsets.items() if 1 <= len(k) <= max_k}

    # ② 关联规则
    rules_raw = pyfpgrowth.generate_association_rules(itemsets, min_confidence)
    t1 = time.time()

    # ③ 格式化 + 提升度
    rules = []
    for ante, (cons, conf) in rules_raw.items():
        ante_set = frozenset(ante)
        con_set = frozenset(cons)
        union = ante_set | con_set
        sup_union = itemsets.get(union, 0) / total
        sup_cons = itemsets.get(cons, 0) / total
        lift = conf / sup_cons if sup_cons else float('inf')
        rules.append({
            'antecedent': ante,
            'consequent': cons,
            'support': sup_union,
            'confidence': conf,
            'lift': lift
        })
    rules.sort(key=lambda x: (x['support'], x['confidence']), reverse=True)
    print(f"FP-Growth 完成：{len(itemsets)} 项集，{len(rules)} 规则，{t1-t0:.2f}s")
    return itemsets, rules

# ------------------------------------------------------------------
# 可视化
# ------------------------------------------------------------------
def visualize(itemsets, rules):
    prefix = "dblp"
    k_dist = defaultdict(int)
    for fs in itemsets:
        k_dist[len(fs)] += 1

    plt.figure(figsize=(6,4))
    plt.bar(k_dist.keys(), k_dist.values(), color='skyblue')
    plt.yscale('log', base=10)
    plt.title('Frequent Itemsets Distribution')
    plt.xlabel('Itemset Size'); plt.ylabel('Count')
    plt.ylabel('Count (log10)')
    plt.tight_layout()
    plt.savefig(f'{prefix}_itemsets.png', dpi=300)
    plt.close()

    if rules:
        confs = [r['confidence'] for r in rules[:50]]
        lifts = [r['lift'] for r in rules[:50]]
        plt.figure(figsize=(6, 4))
        plt.scatter(confs, lifts, alpha=0.7, color='coral')
        plt.title('Top50 Rules: Confidence vs Lift')
        plt.xlabel('Confidence'); plt.ylabel('Lift')
    plt.tight_layout(); plt.savefig(f'{prefix}_rules.png', dpi=300); plt.close()

# ------------------------------------------------------------------
# 主流程
# ------------------------------------------------------------------
def main():
    path = "dblp-py/out_mutl.csv"  # 你的数据文件
    trans = load_transactions(path)

    # 可调参数
    itemsets, rules = fp_mine(trans, min_support=0.00007, min_confidence=0.0001, max_k=5)

    # 打印 TOP10 规则
    print('\nTOP10 关联规则：')
    for i, r in enumerate(rules[:10], 1):
        print(f"{i:02d}. {set(r['antecedent'])} → {set(r['consequent'])}  "
              f"sup={r['support']:.6f}  conf={r['confidence']:.6f}  lift={r['lift']:.3f}")

    # 画图
    visualize(itemsets, rules)

if __name__ == '__main__':
    main()