import pandas as pd
import numpy as np
from itertools import combinations
from collections import defaultdict
import matplotlib.pyplot as plt

# 读取数据
data = open("Dataset2.csv")
df = pd.read_csv(data)


# 数据预处理 - 保持不变
def preprocess_data(df, gender_filter=None):
    """
    预处理数据，可以选择按性别筛选
    """
    if gender_filter:
        filtered_df = df[df['性别'] == gender_filter].copy()
    else:
        filtered_df = df.copy()

    # 将APP列拆分为列表
    transactions = []
    for idx, row in filtered_df.iterrows():
        # apps = row['常用app'].split('、')
        apps = row['大学生活'].split('、')
        # 添加性别作为特征
        if gender_filter is None:  # 只在混合数据中添加性别
            apps.append(row['性别'])
        transactions.append(apps)

    return transactions


# 实现Apriori算法 - 改进版本
class Apriori:
    def __init__(self, min_support=0.6, min_confidence=0.7, remove_gender=False):
        self.min_support = min_support
        self.min_confidence = min_confidence
        self.remove_gender = remove_gender
        self.frequent_itemsets = {}
        self.rules = []

    # ======  核心改造 1：事务级过滤器（不改动外部事务列表）  ======
    def _txn_filter(self, transactions):
        """返回过滤后的事务迭代器（ALL 模式才剔除性别项目）"""
        if not self.remove_gender:
            return transactions
        return [list(set(txn) - {'男', '女'}) for txn in transactions]

    # ======  核心改造 2：集合化支持度计数  ======
    def get_support(self, itemset, transactions):
        fs = frozenset(itemset)
        cnt = sum(1 for txn in transactions if fs.issubset(txn))
        return cnt / len(transactions) if transactions else 0.0

    # 候选生成与剪枝保持原有接口，但内部统一用 sorted-tuple
    def generate_candidates(self, prev_itemsets, k):
        candidates = set()
        itemsets_list = sorted([tuple(sorted(itemset)) for itemset in prev_itemsets])
        for i in range(len(itemsets_list)):
            for j in range(i + 1, len(itemsets_list)):
                itemset1, itemset2 = itemsets_list[i], itemsets_list[j]
                if k > 1 and itemset1[:-1] == itemset2[:-1]:
                    new_itemset = tuple(sorted(itemset1 + (itemset2[-1],)))
                    candidates.add(new_itemset)
                elif k == 1:
                    new_itemset = tuple(sorted(set(itemset1 + itemset2)))
                    candidates.add(new_itemset)
        return candidates

    def prune_candidates(self, candidates, prev_itemsets, k):
        pruned = set()
        sorted_prev = {tuple(sorted(itemset)) for itemset in prev_itemsets}
        for cand in candidates:
            all_sub_frequent = True
            for subset in combinations(sorted(cand), k - 1):
                if tuple(sorted(subset)) not in sorted_prev:
                    all_sub_frequent = False
                    break
            if all_sub_frequent:
                pruned.add(cand)
        return pruned

    # ======  核心改造 3：全程使用过滤后的事务  ======
    def find_frequent_itemsets(self, transactions):
        tx = self._txn_filter(transactions)          # 仅 ALL 模式剔除性别
        sorted_tx = [sorted(t) for t in tx]

        # 1-项集
        item_counts = defaultdict(int)
        for t in sorted_tx:
            for item in t:
                item_counts[item] += 1
        frequent_1 = {tuple([item]): count / len(sorted_tx)
                      for item, count in item_counts.items()
                      if count / len(sorted_tx) >= self.min_support}
        self.frequent_itemsets[1] = frequent_1

        # k-项集（k>=2）
        k = 2
        while True:
            candidates = self.generate_candidates(self.frequent_itemsets[k - 1].keys(), k - 1)
            candidates = self.prune_candidates(candidates, self.frequent_itemsets[k - 1].keys(), k)
            frequent_k = {}
            for cand in candidates:
                sup = self.get_support(cand, sorted_tx)
                if sup >= self.min_support:
                    frequent_k[tuple(sorted(cand))] = sup
            if not frequent_k:
                break
            self.frequent_itemsets[k] = frequent_k
            k += 1

    # ======  核心改造 4：规则生成全程集合化 + 去重  ======
    def generate_rules(self):
        self.rules = []
        seen = set()
        for k, itemsets in self.frequent_itemsets.items():
            if k < 2:
                continue
            for itemset in itemsets:
                fs_item = frozenset(itemset)
                # ALL 模式下跳过含性别的项集
                if self.remove_gender and fs_item & {'男', '女'}:
                    continue
                for i in range(1, len(fs_item)):
                    for ant in combinations(sorted(fs_item), i):
                        ant_set = frozenset(ant)
                        cons_set = fs_item - ant_set
                        if not cons_set:
                            continue
                        # 计算置信度
                        sup_ant = self.get_support(ant_set, [list(s) for s in
                                                             [frozenset(it) for it in
                                                              self.frequent_itemsets[len(ant_set)].keys()]])
                        sup_item = itemsets[itemset]
                        if sup_ant == 0:
                            continue
                        conf = sup_item / sup_ant
                        if conf >= self.min_confidence:
                            sup_cons = self.get_support(cons_set, [list(s) for s in
                                                                   [frozenset(it) for it in
                                                                    self.frequent_itemsets[len(cons_set)].keys()]])
                            lift = conf / sup_cons if sup_cons else float('inf')
                            rule_key = (ant_set, cons_set)
                            if rule_key in seen:
                                continue
                            seen.add(rule_key)
                            self.rules.append({
                                'antecedent': tuple(sorted(ant_set)),
                                'consequent': tuple(sorted(cons_set)),
                                'support': sup_item,
                                'confidence': conf,
                                'lift': lift
                            })
        self.rules.sort(key=lambda x: (x['support'], x['confidence']), reverse=True)

    def fit(self, transactions):
        self.find_frequent_itemsets(transactions)
        self.generate_rules()
        return self


# ---------------- 以下与原文件完全一致 ----------------
def analyze_gender_groups():
    results = {}
    print("正在分析所有人数据...")
    all_tx = preprocess_data(df, None)
    results['all'] = Apriori(min_support=0.5, min_confidence=0.6, remove_gender=True).fit(all_tx)

    print("正在分析女生数据...")
    f_tx = preprocess_data(df, '女')
    results['female'] = Apriori(min_support=0.5, min_confidence=0.6, remove_gender=False).fit(f_tx)

    print("正在分析男生数据...")
    m_tx = preprocess_data(df, '男')
    results['male'] = Apriori(min_support=0.5, min_confidence=0.6, remove_gender=False).fit(m_tx)
    return results
# 运行分析
results = analyze_gender_groups()


# 显示结果
def display_results(results):
    """显示分析结果"""
    for group_name, model in results.items():
        print(f"\n{'=' * 50}")
        print(f"{group_name.upper()} 关联规则分析结果")
        print(f"{'=' * 50}")

        print(f"\n频繁项集:")
        for k, itemsets in model.frequent_itemsets.items():
            # 对项集进行排序输出
            sorted_itemsets = sorted(itemsets.items(), key=lambda x: (-x[1], x[0]))
            print(f"  {k}-项集: {len(itemsets)}个")
            for itemset, support in sorted_itemsets[:5]:  # 显示前5个
                print(f"    {itemset}: {support:.3f}")
            if len(itemsets) > 5:
                print(f"    ... 还有{len(itemsets) - 5}个")

        print(f"\n关联规则 (共{len(model.rules)}条):")
        for i, rule in enumerate(model.rules[:10]):  # 显示前10条规则
            print(f"  规则 {i + 1}: {rule['antecedent']} => {rule['consequent']}")
            print(f"    支持度: {rule['support']:.3f}, 置信度: {rule['confidence']:.3f}, 提升度: {rule['lift']:.3f}")


display_results(results)


# 比较分析 - 改进版本
def comparative_analysis(results):
    """进行比较分析"""
    print(f"\n{'=' * 60}")
    print("比较分析")
    print(f"{'=' * 60}")

    # 统计信息比较
    comparison_data = []
    for group_name, model in results.items():
        total_itemsets = sum(len(itemsets) for itemsets in model.frequent_itemsets.values())
        comparison_data.append({
            '群体': group_name,
            '频繁项集总数': total_itemsets,
            '关联规则数': len(model.rules),
            '最大项集大小': max(model.frequent_itemsets.keys()) if model.frequent_itemsets else 0
        })

    comparison_df = pd.DataFrame(comparison_data)
    print("\n各群体关联规则挖掘结果统计:")
    print(comparison_df)

    # 找出共同的频繁项
    all_items = set()
    for model in results.values():
        for itemsets in model.frequent_itemsets.values():
            for itemset in itemsets.keys():
                all_items.update(itemset)

    print(f"\n所有群体中出现的不同项总数: {len(all_items)}")

    # 分析性别特定的模式 - 使用集合比较，忽略顺序
    print(f"\n性别特定模式分析:")

    # 女性特有模式 - 使用frozenset比较，忽略顺序
    female_rules = [(frozenset(rule['antecedent']), frozenset(rule['consequent'])) for rule in results['female'].rules]
    male_rules = [(frozenset(rule['antecedent']), frozenset(rule['consequent'])) for rule in results['male'].rules]
    all_rules = [(frozenset(rule['antecedent']), frozenset(rule['consequent'])) for rule in results['all'].rules]

    female_specific = set(female_rules) - set(male_rules)
    male_specific = set(male_rules) - set(female_rules)
    common_rules = set(female_rules) & set(male_rules)

    print(f"女性特有规则: {len(female_specific)}条")
    print(f"男性特有规则: {len(male_specific)}条")
    print(f"男女共同规则: {len(common_rules)}条")

    # 显示一些特有规则
    print(f"\n女性特有规则示例:")
    for rule in list(female_specific)[:3]:
        antecedent, consequent = rule
        print(f"  {tuple(sorted(antecedent))} => {tuple(sorted(consequent))}")

    print(f"\n男性特有规则示例:")
    for rule in list(male_specific)[:3]:
        antecedent, consequent = rule
        print(f"  {tuple(sorted(antecedent))} => {tuple(sorted(consequent))}")


# 执行比较分析
comparative_analysis(results)


# 可视化结果
def visualize_results(results):
    """可视化分析结果"""
    # 准备数据
    groups = list(results.keys())
    rules_count = [len(model.rules) for model in results.values()]
    itemsets_count = [sum(len(itemsets) for itemsets in model.frequent_itemsets.values())
                      for model in results.values()]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

    # 关联规则数量比较
    bars1 = ax1.bar(groups, rules_count, color=['skyblue', 'lightcoral', 'lightgreen'])
    ax1.set_title('associate rule num on genders')
    ax1.set_ylabel('asso rules num')
    for bar in bars1:
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2., height,
                 f'{int(height)}', ha='center', va='bottom')

    # 频繁项集数量比较
    bars2 = ax2.bar(groups, itemsets_count, color=['skyblue', 'lightcoral', 'lightgreen'])
    ax2.set_title('frequent itemsets num on genders')
    ax2.set_ylabel('itemsets num')
    for bar in bars2:
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2., height,
                 f'{int(height)}', ha='center', va='bottom')

    plt.tight_layout()
    plt.savefig('apriori_improved_dataset1.png')
    plt.show()


# 显示可视化结果
visualize_results(results)