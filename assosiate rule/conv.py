import random
import csv
import re

def remove_single_item_rows_and_filter_capital(input_file, output_file, sample_size=50000, max_columns=None):
    """
    删除CSV中有效元素只有1个的行，过滤掉首字母没有大写的项，
    用"?"填充缺省项使每行保持相同列数，并随机选择指定数量的样本
    """
    print(f"处理文件: {input_file}")

    kept_rows = 0
    removed_rows = 0
    total_items_removed = 0
    all_filtered_rows = []
    max_row_length = 0

    # 第一步：处理所有行，收集过滤后的数据
    with open(input_file, 'r', encoding='utf-8') as infile:
        reader = csv.reader(infile)

        for i, row in enumerate(reader):
            # 过滤空值和"?"，统计有效元素
            valid_items = [item.strip() for item in row if item.strip() and item.strip() != '?']

            # 过滤掉首字母没有大写的项
            filtered_items = []
            items_removed = 0

            for item in valid_items:
                # 检查首字母是否为大写
                if item and item[0].isupper():
                    filtered_items.append(item)
                else:
                    items_removed += 1

            total_items_removed += items_removed

            # 如果过滤后的有效元素数量大于1，则保留该行
            if len(filtered_items) > 1:
                all_filtered_rows.append(filtered_items)
                max_row_length = max(max_row_length, len(filtered_items))
                kept_rows += 1
            else:
                removed_rows += 1

            # 进度显示
            if i % 10000 == 0 and i > 0:
                print(f"已处理 {i} 行，保留 {kept_rows} 行，删除 {removed_rows} 行，移除项 {total_items_removed} 个")

    print(f"过滤完成，共保留 {len(all_filtered_rows)} 行")

    # 第二步：随机抽样
    if sample_size and sample_size < len(all_filtered_rows):
        print(f"随机抽取 {sample_size} 个样本...")
        sampled_rows = random.sample(all_filtered_rows, sample_size)
    else:
        print("样本数量大于或等于总行数，使用全部数据")
        sampled_rows = all_filtered_rows

    # 如果指定了最大列数，使用指定的值
    if max_columns and max_columns > max_row_length:
        max_row_length = max_columns

    print(f"最大行长度: {max_row_length}")

    # 第三步：用"?"填充所有行到相同长度，并写入输出文件
    with open(output_file, 'w', encoding='utf-8', newline='') as outfile:
        writer = csv.writer(outfile)

        for filtered_row in sampled_rows:
            # 用"?"填充到最大长度
            padded_row = filtered_row + ['?'] * (max_row_length - len(filtered_row))
            writer.writerow(padded_row)

    print(f"处理完成！")
    print(f"总处理行数: {kept_rows + removed_rows}")
    print(f"保留行数: {kept_rows}")
    print(f"删除行数: {removed_rows}")
    print(f"移除的项数: {total_items_removed}")
    print(f"最终样本数量: {len(sampled_rows)}")
    print(f"输出文件: {output_file}")
    print(f"每行固定列数: {max_row_length}")

    # 返回抽样后的数据，便于进一步分析
    return sampled_rows, max_row_length

# 更严格的版本：只保留完全由大写字母开头的单词组成的项
def remove_single_item_rows_and_filter_capital_strict(input_file, output_file):
    """
    严格版本：删除单元素行，并过滤掉首字母没有大写的项
    同时确保项是有效的单词（不包含特殊字符）
    """
    print(f"处理文件: {input_file}")

    kept_rows = 0
    removed_rows = 0
    total_items_removed = 0

    with open(input_file, 'r', encoding='utf-8') as infile, \
            open(output_file, 'w', encoding='utf-8', newline='') as outfile:

        reader = csv.reader(infile)
        writer = csv.writer(outfile)

        for i, row in enumerate(reader):
            # 第一步：过滤空值和"?"，统计有效元素
            valid_items = [item.strip() for item in row if item.strip() and item.strip() != '?']

            # 第二步：过滤掉首字母没有大写的项，并且确保是有效的单词
            filtered_items = []
            items_removed = 0

            for item in valid_items:
                # 检查首字母是否为大写，并且看起来像是一个有效的名字/单词
                if (item and
                        item[0].isupper() and
                        re.match(r'^[A-Za-z][A-Za-z0-9._]*$', item)):
                    filtered_items.append(item)
                else:
                    items_removed += 1

            total_items_removed += items_removed

            # 第三步：如果过滤后的有效元素数量大于1，则保留该行
            if len(filtered_items) > 1:
                writer.writerow(filtered_items)
                kept_rows += 1
            else:
                removed_rows += 1

            # 进度显示
            if i % 10000 == 0 and i > 0:
                print(f"已处理 {i} 行，保留 {kept_rows} 行，删除 {removed_rows} 行，移除项 {total_items_removed} 个")

    print(f"处理完成！")
    print(f"总处理行数: {kept_rows + removed_rows}")
    print(f"保留行数: {kept_rows}")
    print(f"删除行数: {removed_rows}")
    print(f"移除的项数: {total_items_removed}")
    print(f"输出文件: {output_file}")


# 分析版本：先分析数据，然后提供过滤选项
def analyze_and_filter_capital(input_file, output_file):
    """
    分析数据并提供详细的过滤报告
    """
    print(f"分析文件: {input_file}")

    capital_items = []
    non_capital_items = []
    single_char_items = []

    with open(input_file, 'r', encoding='utf-8') as infile:
        reader = csv.reader(infile)

        for i, row in enumerate(reader):
            valid_items = [item.strip() for item in row if item.strip() and item.strip() != '?']

            for item in valid_items:
                if len(item) == 1:
                    single_char_items.append(item)
                elif item and item[0].isupper():
                    capital_items.append(item)
                else:
                    non_capital_items.append(item)

            if i % 10000 == 0 and i > 0:
                print(f"已分析 {i} 行...")

    print(f"分析完成！")
    print(f"首字母大写项数: {len(capital_items)}")
    print(f"首字母非大写项数: {len(non_capital_items)}")
    print(f"单字符项数: {len(single_char_items)}")

    # 显示一些示例
    print(f"\n首字母非大写项示例 (前10个):")
    for item in non_capital_items[:10]:
        print(f"  {item}")

    print(f"\n单字符项示例 (前10个):")
    for item in single_char_items[:10]:
        print(f"  {item}")

    # 询问用户是否继续过滤
    response = input(f"\n是否继续过滤并生成新文件? (y/n): ")
    if response.lower() == 'y':
        remove_single_item_rows_and_filter_capital(input_file, output_file)
    else:
        print("操作已取消")


# 使用示例
if __name__ == "__main__":
    input_file = "dblp-py/out.csv"
    output_file = "dblp-py/out_mutl.csv"

    # 方法1：基本过滤
    remove_single_item_rows_and_filter_capital(input_file, output_file)

    # 方法2：先分析再过滤
    # analyze_and_filter_capital(input_file, output_file)

    # 方法3：严格过滤
    # remove_single_item_rows_and_filter_capital_strict(input_file, output_file)