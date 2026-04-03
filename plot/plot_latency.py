import os
import re
import matplotlib.pyplot as plt
import numpy as np

def parse_latency_file(filepath):
    """解析latency結果文件"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    data = {}
    # 提取 E2E Orchestrator + Porch
    match = re.search(r'E2E Orchestrator \+ Porch:\s+([\d.]+)s', content)
    if match:
        data['E2E Orchestrator + Porch'] = float(match.group(1))
    
    # 提取 ConfigSync
    match = re.search(r'ConfigSync \(Git → Cluster\):\s+([\d.]+)s', content)
    if match:
        data['ConfigSync'] = float(match.group(1))
    
    # 提取 srsran-operator
    match = re.search(r'srsran-operator \(ConfigMap\):\s+([\d.]+)s', content)
    if match:
        data['srsran-operator'] = float(match.group(1))
    
    # 提取 TOTAL
    match = re.search(r'TOTAL:\s+([\d.]+)s', content)
    if match:
        data['TOTAL'] = float(match.group(1))
    
    return data

def main():
    # 讀取所有數據文件
    exp_dir = os.path.join('..', 'exp')
    all_data = {
        'E2E Orchestrator + Porch': [],
        'ConfigSync': [],
        'srsran-operator': [],
        'TOTAL': []
    }
    
    for filename in os.listdir(exp_dir):
        if filename.startswith('latency-result-') and filename.endswith('.txt'):
            filepath = os.path.join(exp_dir, filename)
            data = parse_latency_file(filepath)
            for key in all_data.keys():
                if key in data:
                    all_data[key].append(data[key])
    
    # 創建圖表：所有組件在同一個plot
    fig, ax = plt.subplots(1, 1, figsize=(12, 7))
    
    # 所有組件
    components = ['E2E Orchestrator + Porch', 'ConfigSync', 'srsran-operator', 'TOTAL']
    data_to_plot = [all_data[comp] for comp in components]
    
    bp = ax.boxplot(data_to_plot, labels=components, patch_artist=True)
    ax.set_ylabel('Latency (seconds)', fontsize=12)
    ax.set_title(f'E2E Intent Deployment Pipeline Latency Analysis (n={len(all_data["TOTAL"])} runs)', 
                 fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3, axis='y')
    ax.tick_params(axis='x', rotation=20, labelsize=10)
    
    # 為box plot上色
    colors = ['#FF6B6B', '#F38181', '#95E1D3', '#4ECDC4']
    for patch, color in zip(bp['boxes'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)
    
    # 添加統計信息在圖表上方，避免擋到box
    y_max = ax.get_ylim()[1]
    for i, comp in enumerate(components):
        data_points = all_data[comp]
        mean_val = np.mean(data_points)
        median_val = np.median(data_points)
        # 將文字放在box上方
        box_top = np.percentile(data_points, 75)  # Q3
        text_y = max(data_points) + (y_max - max(data_points)) * 0.1
        ax.text(i + 1, text_y, 
               f'μ={mean_val:.2f}s\nM={median_val:.2f}s',
               ha='center', va='bottom', fontsize=8, 
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.6, pad=0.3))
    plt.tight_layout()
    
    # 儲存圖表
    output_file = os.path.join('..', 'image', 'latency_boxplot.png')
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f'圖表已儲存至: {output_file}')
    
    # 顯示圖表
    plt.show()
    
    # 打印統計摘要
    print('\n=== 統計摘要 ===')
    for comp in all_data.keys():
        data_points = all_data[comp]
        print(f'\n{comp}:')
        print(f'  樣本數: {len(data_points)}')
        print(f'  平均值: {np.mean(data_points):.3f}s')
        print(f'  中位數: {np.median(data_points):.3f}s')
        print(f'  標準差: {np.std(data_points):.3f}s')
        print(f'  最小值: {np.min(data_points):.3f}s')
        print(f'  最大值: {np.max(data_points):.3f}s')

if __name__ == '__main__':
    main()
