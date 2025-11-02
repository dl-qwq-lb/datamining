import numpy as np
from itertools import combinations
from collections import defaultdict
import time

# 读取数据 - 处理作者合作数据
try:
    # 尝试读取CSV文件
    data = open("dblp-py/out_mutl.csv")

    # 读取所有行
    lines = data.readlines()

    # 处理数据
    transactions = []
    for line in lines:
        # 分割每行的作者
        authors = line.strip().split(',')
        # 过滤掉空值和"?"
        valid_authors = [author.strip() for author in authors if author.strip() and author.strip() != '?']
        # 去重（同一行中可能有重复作者）
        unique_authors = list(set(valid_authors))
        if unique_authors:  # 只添加非空交易
            transactions.append(unique_authors)

    print(f"成功读取 {len(transactions)} 条有效交易记录")

except FileNotFoundError:
    print("文件 out.csv 未找到")
    exit(1)
# 实现Apriori算法
class OptimizedApriori:
    def __init__(self, min_support=0.001, min_confidence=0.5):
        self.min_support = min_support
        self.min_confidence = min_confidence
        self.frequent_itemsets = {}
        self.rules = []

    def _calculate_support_batch(self, candidates, transactions):
        support_counts = {}
        # 预先把每条事务转成 frozenset，加速后续 issubset
        tx_sets = [frozenset(tx) for tx in transactions]
        for cand in candidates:
            cnt = sum(1 for tx in tx_sets if cand.issubset(tx))
            support_counts[cand] = cnt / len(transactions)
        return support_counts

    def _count_items(self, transactions):
        """快速统计单项出现次数"""
        item_counts = defaultdict(int)
        for transaction in transactions:
            for item in transaction:
                item_counts[item] += 1
        return item_counts

    def _get_frequent_1_itemsets(self, transactions):
        tx_sets = [frozenset(tx) for tx in transactions]
        item_counts = defaultdict(int)
        for tx in tx_sets:
            for item in tx:
                item_counts[item] += 1
        total = len(transactions)
        frequent_1 = {frozenset([item]): count / total
                      for item, count in item_counts.items()
                      if count / total >= self.min_support}
        return frequent_1

    def _generate_candidates(self, prev_itemsets, k):
        candidates = set()
        item_list = list(prev_itemsets.keys())
        for i in range(len(item_list)):
            for j in range(i + 1, len(item_list)):
                union = item_list[i] | item_list[j]
                if len(union) == k:
                    candidates.add(union)
        return candidates

    def _prune_candidates(self, candidates, prev_itemsets, k):
        pruned = set()
        for cand in candidates:
            # 所有 k-1 子集必须也在 prev_itemsets 中
            all_frequent = True
            for item in cand:
                subset = cand - {item}
                if subset not in prev_itemsets:
                    all_frequent = False
                    break
            if all_frequent:
                pruned.add(cand)
        return pruned

    def find_frequent_itemsets(self, transactions, max_k=None):
        tx_sets = [frozenset(tx) for tx in transactions]
        total = len(tx_sets)

        print("寻找频繁1-项集...")
        start = time.time()
        self.frequent_itemsets[1] = self._get_frequent_1_itemsets(transactions)
        print(f"频繁1-项集完成: {len(self.frequent_itemsets[1])} 个, 耗时: {time.time() - start:.2f}s")

        k = 2
        while True:
            if max_k and k > max_k:
                break
            if k - 1 not in self.frequent_itemsets or not self.frequent_itemsets[k - 1]:
                break

            print(f"寻找频繁{k}-项集...")
            start = time.time()
            candidates = self._generate_candidates(self.frequent_itemsets[k - 1], k)
            candidates = self._prune_candidates(candidates, self.frequent_itemsets[k - 1], k)
            if not candidates:
                break
            support_map = self._calculate_support_batch(candidates, transactions)
            frequent_k = {cand: sup for cand, sup in support_map.items() if sup >= self.min_support}
            print(f"  找到 {len(frequent_k)} 个频繁{k}-项集, 耗时: {time.time() - start:.2f}s")
            if not frequent_k:
                break
            self.frequent_itemsets[k] = frequent_k
            k += 1

    def generate_rules_optimized(self, min_confidence=None):
        if min_confidence is None:
            min_confidence = self.min_confidence
        self.rules = []
        rule_keys = set()
        print("生成关联规则...")
        start = time.time()
        rule_cnt = 0
        for k, itemsets in self.frequent_itemsets.items():
            if k < 2:
                continue
            for itemset, sup_item in itemsets.items():
                for i in range(1, len(itemset)):
                    for ant_indices in combinations(sorted(itemset), i):
                        ant_set = frozenset(ant_indices)
                        con_set = itemset - ant_set
                        if not con_set:
                            continue
                        sup_ant = self.frequent_itemsets[len(ant_set)].get(ant_set, 0)
                        if sup_ant == 0:
                            continue
                        conf = sup_item / sup_ant
                        if conf >= min_confidence:
                            sup_con = self.frequent_itemsets[len(con_set)].get(con_set, 0)
                            lift = conf / sup_con if sup_con else float('inf')
                            key = (ant_set, con_set)
                            if key in rule_keys:
                                continue
                            rule_keys.add(key)
                            self.rules.append({
                                'antecedent': ant_set,
                                'consequent': con_set,
                                'support': sup_item,
                                'confidence': conf,
                                'lift': lift
                            })
                            rule_cnt += 1
        print(f"关联规则生成完成: 共 {len(self.rules)} 条, 耗时: {time.time() - start:.2f}s")

    def fit(self, transactions, max_k=None):
        self.find_frequent_itemsets(transactions, max_k)
        self.generate_rules_optimized()
        return self

def analyze_data_optimized(transactions):
    """分析数据并生成报告（优化版）"""
    print("=" * 60)
    print("数据概览")
    print("=" * 60)

    # 基本统计
    print(f"总交易数: {len(transactions)}")

    # 统计每个交易的长度
    transaction_lengths = [len(t) for t in transactions]
    print(f"平均每交易作者数: {np.mean(transaction_lengths):.2f}")
    print(f"最大交易作者数: {max(transaction_lengths)}")
    print(f"最小交易作者数: {min(transaction_lengths)}")

    # 统计所有作者
    all_authors = []
    for transaction in transactions:
        all_authors.extend(transaction)

    unique_authors = set(all_authors)
    print(f"唯一作者数: {len(unique_authors)}")
    print(f"总作者出现次数: {len(all_authors)}")

    # 最常出现的作者
    author_counts = {}
    for author in all_authors:
        author_counts[author] = author_counts.get(author, 0) + 1

    top_authors = sorted(author_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    print("\n最常出现的作者TOP10:")
    for author, count in top_authors:
        support = count / len(transactions)
        print(f"  {author}: 出现{count}次, 支持度{support:.6f}")

    return unique_authors, author_counts


# 优化的Apriori分析
def run_optimized_apriori_analysis(transactions, min_support=0.0002, min_confidence=0.5, max_k=None):
    """运行优化的Apriori分析"""
    print("\n" + "=" * 60)
    print("优化的关联规则分析")
    print("=" * 60)

    start_time = time.time()
    apriori = OptimizedApriori(min_support=min_support, min_confidence=min_confidence)
    apriori.fit(transactions, max_k)

    total_time = time.time() - start_time
    print(f"\n总运行时间: {total_time:.2f}秒")
    print(f"使用参数: 最小支持度={min_support}, 最小置信度={min_confidence}")

    # 显示频繁项集
    print(f"\n频繁项集统计:")
    total_itemsets = 0
    max_itemset_size = 0
    for k, itemsets in apriori.frequent_itemsets.items():
        print(f"  {k}-项集: {len(itemsets)}个")
        total_itemsets += len(itemsets)
        max_itemset_size = max(max_itemset_size, k)

    print(f"频繁项集总数: {total_itemsets}")
    print(f"最大项集大小: {max_itemset_size}")

    # 显示最重要的频繁项集
    print(f"\n最重要的频繁项集 (按支持度排序):")
    all_itemsets = []
    for k, itemsets in apriori.frequent_itemsets.items():
        for itemset, support in itemsets.items():
            all_itemsets.append((itemset, support, k))

    # 按支持度排序
    all_itemsets.sort(key=lambda x: x[1], reverse=True)

    for i, (itemset, support, k) in enumerate(all_itemsets[:10]):
        print(f"  {i + 1}. {itemset}: 支持度={support:.6f} ({k}-项集)")

    # 显示关联规则
    print(f"\n关联规则 (共{len(apriori.rules)}条):")

    if apriori.rules:
        # 按置信度排序
        apriori.rules.sort(key=lambda x: x['confidence'], reverse=True)

        for i, rule in enumerate(apriori.rules[:15]):  # 显示前15条规则
            print(f"  规则 {i + 1}: {rule['antecedent']} => {rule['consequent']}")
            print(f"    支持度: {rule['support']:.6f}, 置信度: {rule['confidence']:.3f}, 提升度: {rule['lift']:.3f}")
    else:
        print("  未找到满足条件的关联规则")

    return apriori


# 主程序
def main_optimized():
    """优化的主程序"""
    print("开始分析作者合作模式...")

    # 分析数据概览
    unique_authors, author_counts = analyze_data_optimized(transactions)

    # 运行优化的Apriori分析
    # 可以设置max_k来限制最大项集大小，避免计算时间过长
    apriori = run_optimized_apriori_analysis(
        transactions,
        min_support=0.00001,
        min_confidence=0.00001,
        max_k=5  # 限制最大项集大小为5，可以根据需要调整
    )

    # 可视化结果（可选，如果数据量大可以跳过）
    # visualize_results(apriori, author_counts)

    # 生成总结报告
    print("\n" + "=" * 60)
    print("分析总结")
    print("=" * 60)

    # 找出最强的合作模式
    if apriori.rules:
        strongest_rule = max(apriori.rules, key=lambda x: x['confidence'])
        print(f"最强关联规则: {strongest_rule['antecedent']} => {strongest_rule['consequent']}")
        print(f"  置信度: {strongest_rule['confidence']:.3f}, 支持度: {strongest_rule['support']:.6f}")

    # 找出最常见的合作团队
    if 2 in apriori.frequent_itemsets and apriori.frequent_itemsets[2]:
        common_pairs = sorted(apriori.frequent_itemsets[2].items(),
                              key=lambda x: x[1], reverse=True)[:5]
        print(f"\n最常见的作者合作对:")
        for i, (pair, support) in enumerate(common_pairs):
            print(f"  {i + 1}. {pair}: 支持度={support:.6f}")


# 使用优化的版本
if __name__ == "__main__":
    main_optimized()