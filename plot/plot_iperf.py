import matplotlib.pyplot as plt
import re
import sys
import argparse
import os

def parse_iperf_log(filename):
    """
    解析 iperf3 Server 端 Log
    回傳: list of (time_end, bitrate_mbps, jitter_ms, loss_percent)
    """
    data = []
    # 正則表達式匹配：時間區間, 傳輸量, 單位, Bitrate, 單位, Jitter, 丟包數, 總包數, 丟包率
    # 範例: [  5]   2.00-3.00   sec   361 KBytes  2.96 Mbits/sec  0.569 ms  0/262 (0%)
    pattern = re.compile(
        r"\[\s*\d+\]\s+(\d+\.\d+)-(\d+\.\d+)\s+sec\s+.*?\s+(\d+\.?\d*)\s+([KM]bits/sec)\s+(\d+\.?\d*)\s+ms\s+\d+/\d+\s+\((\d+(?:\.\d+)?)%\)"
    )

    try:
        with open(filename, 'r') as f:
            lines = f.readlines()
            for line in lines:
                if "receiver" in line: continue # 跳過 summary 行
                match = pattern.search(line)
                if match:
                    t_end = float(match.group(2))
                    bitrate_val = float(match.group(3))
                    bitrate_unit = match.group(4)
                    jitter = float(match.group(5))
                    loss = float(match.group(6))

                    # 統一單位轉為 Mbps
                    if bitrate_unit == "Kbits/sec":
                        bitrate_val /= 1000.0
                    
                    data.append({
                        'time': t_end,
                        'bitrate': bitrate_val,
                        'jitter': jitter,
                        'loss': loss
                    })
    except FileNotFoundError:
        print(f"Error: File {filename} not found.")
        sys.exit(1)
        
    return data

def plot_data(files_config):
    """
    繪製圖表
    files_config: list of dict {'file': path, 'offset': offset, 'label': label}
    """
    # 建立一個 3x1 的子圖，並設定整個圖表的大小
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 12), sharex=True)
    
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728'] # 預設顏色
    
    for idx, config in enumerate(files_config):
        data = parse_iperf_log(config['file'])
        if not data:
            continue
            
        offset = config['offset']
        label = config['label']
        color = colors[idx % len(colors)]
        
        # 準備 X, Y 數據
        t = [d['time'] + offset for d in data]
        bw = [d['bitrate'] for d in data]
        loss = [d['loss'] for d in data]
        jit = [d['jitter'] for d in data]
        
        # 1. Throughput Plot
        ax1.plot(t, bw, label=label, color=color, linewidth=2, marker='.', markersize=5)
        
        # 2. Packet Loss Plot
        ax2.plot(t, loss, label=label, color=color, linewidth=2, linestyle='--')
        
        # 3. Jitter Plot
        ax3.plot(t, jit, label=label, color=color, linewidth=1.5)

    # 設定子圖表樣式
    ax1.set_title('Throughput (QoS Verification)', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Bitrate (Mbps)', fontsize=10)
    ax1.grid(True, linestyle='--', alpha=0.6)
    ax1.legend(loc='upper right', fontsize=9)
    
    ax2.set_title('Packet Loss Ratio', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Loss (%)', fontsize=10)
    ax2.set_ylim(-5, 105) # 固定 0-100%
    ax2.grid(True, linestyle='--', alpha=0.6)
    
    ax3.set_title('Jitter (Latency Variation)', fontsize=12, fontweight='bold')
    ax3.set_ylabel('Jitter (ms)', fontsize=10)
    ax3.set_xlabel('Time (seconds)', fontsize=10)
    ax3.grid(True, linestyle='--', alpha=0.6)

    # 添加總標題
    fig.suptitle('URLLC vs. eMBB with Nephio deployment', fontsize=14, fontweight='bold', y=0.99)

    # [關鍵修正] 調整佈局，為頂部和底部標題預留空間
    # rect=[left, bottom, right, top] 指定子圖區域的邊界
    plt.tight_layout(rect=[0, 0.03, 1, 0.96])
    
    # 儲存圖表
    output_file = os.path.join('..', 'image', 'iperf_plot.png')
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f'圖表已儲存至: {output_file}')
    
    plt.show()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="URLLC vs. eMBB with Nephio deployment")
    parser.add_argument('inputs', metavar='file:offset:label', type=str, nargs='+',
                        help='Input format: filename.log:OFFSET_SECONDS:LABEL_NAME (e.g. embb.log:0:eMBB)')
    
    args = parser.parse_args()
    
    parsed_configs = []
    for item in args.inputs:
        try:
            parts = item.split(':')
            if len(parts) == 1:
                parsed_configs.append({'file': parts[0], 'offset': 0, 'label': parts[0]})
            elif len(parts) == 2:
                parsed_configs.append({'file': parts[0], 'offset': float(parts[1]), 'label': parts[0]})
            elif len(parts) >= 3:
                parsed_configs.append({'file': parts[0], 'offset': float(parts[1]), 'label': parts[2]})
        except ValueError:
            print(f"Error parsing argument: {item}. Use format file:offset:label")
            sys.exit(1)

    print(f"Plotting {len(parsed_configs)} files...")
    plot_data(parsed_configs)