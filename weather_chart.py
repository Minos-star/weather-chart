# -*- coding: utf-8 -*-
"""
天气数据API获取与可视化 - Open-Meteo版（免费无需注册）
支持全中国城市查询和多城市温度对比
"""

import requests
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
import json
from datetime import datetime
from pathlib import Path

# ========== 从 JSON 文件加载城市经纬度数据 ==========
with open('cities.json', 'r', encoding='utf-8') as f:
    CITY_COORDS = json.load(f)

# 设置中文字体支持
matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS']
matplotlib.rcParams['axes.unicode_minus'] = False

# ========== 天气代码映射 (WMO标准) ==========
WEATHER_CODES = {
    0: "晴", 1: "晴间多云", 2: "多云", 3: "阴",
    45: "雾", 48: "雾凇",
    51: "小毛毛雨", 53: "中毛毛雨", 55: "大毛毛雨",
    61: "小雨", 63: "中雨", 65: "大雨",
    71: "小雪", 73: "中雪", 75: "大雪",
    80: "小阵雨", 81: "中阵雨", 82: "大阵雨",
    95: "雷暴", 96: "雷暴伴冰雹", 99: "雷暴大冰雹"
}

def get_next_chart_number(prefix, extension):
    """获取下一个可用的图表编号"""
    existing = sorted(Path('.').glob(f'{prefix}*.{extension}'))
    if not existing:
        return 1
    max_num = 0
    for f in existing:
        try:
            num = int(f.stem.split('_')[-1])
            if num > max_num:
                max_num = num
        except ValueError:
            continue
    return max_num + 1

def get_city_coords(city_name):
    """获取城市经纬度"""
    if city_name in CITY_COORDS:
        return CITY_COORDS[city_name]
    return None

def fuzzy_match_city(input_name):
    """模糊匹配城市名
    1. 优先精确匹配（忽略大小写）
    2. 如果没有精确匹配，返回包含输入词的城市
    3. 最多返回5个建议
    """
    if not input_name:
        return []
    
    # 精确匹配（忽略大小写）
    for name in CITY_COORDS.keys():
        if name.lower() == input_name.lower():
            return [name]
    
    # 包含匹配（输入词是城市名的一部分）
    input_lower = input_name.lower()
    matches = []
    for name in CITY_COORDS.keys():
        if input_lower in name.lower():
            matches.append(name)
        # 避免重复添加已精确匹配的
        if name.lower() == input_lower:
            matches = [name]
            break
    
    return matches[:5]

def get_7day_forecast(lat, lon):
    """获取7天天气预报 - Open-Meteo免费API"""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,relative_humidity_2m_mean,weather_code",
        "timezone": "Asia/Shanghai",
        "forecast_days": 7
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        daily_data = data.get("daily")
        if not daily_data or not daily_data.get("time"):
            return None, "empty"
        
        return daily_data, "success"
    except requests.exceptions.Timeout:
        return None, "timeout"
    except requests.exceptions.RequestException:
        return None, "network"
    except Exception:
        return None, "error"

def save_to_csv(city_name, forecast_data):
    """保存单个城市的天气数据到CSV"""
    dates = forecast_data["time"]
    temps_max = forecast_data["temperature_2m_max"]
    temps_min = forecast_data["temperature_2m_min"]
    humidity = forecast_data["relative_humidity_2m_mean"]
    weather_texts = [WEATHER_CODES.get(code, f"代码{code}") for code in forecast_data["weather_code"]]
    
    weather_data = {
        '日期': dates,
        '最高温': temps_max,
        '最低温': temps_min,
        '湿度': humidity,
        '天气': weather_texts
    }
    
    df = pd.DataFrame(weather_data)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 获取城市拼音
    city_pinyin = CITY_COORDS.get(city_name, {}).get('pinyin', 'unknown')
    
    csv_filename = f"{city_pinyin}_weather_{timestamp}.csv"
    df.to_csv(csv_filename, index=False, encoding='utf-8-sig')
    
    return csv_filename

def draw_single_city_chart(city_name, forecast_data, chart_num):
    """绘制单个城市的天气图表"""
    dates = forecast_data["time"]
    temps_max = forecast_data["temperature_2m_max"]
    temps_min = forecast_data["temperature_2m_min"]
    humidity = forecast_data["relative_humidity_2m_mean"]
    dates_display = [d.replace("2026-", "") for d in dates]
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    # 左图：温度折线图
    axes[0].plot(dates_display, temps_max, marker='o', linewidth=2, color='#FF6B6B', label='最高温', markersize=8)
    axes[0].plot(dates_display, temps_min, marker='s', linewidth=2, color='#4ECDC4', label='最低温', markersize=8)
    axes[0].fill_between(dates_display, temps_min, temps_max, alpha=0.2, color='#FFD93D')
    axes[0].set_title(f'{city_name} 未来7天温度变化', fontsize=16, fontweight='bold')
    axes[0].set_xlabel('日期', fontsize=12)
    axes[0].set_ylabel('温度 (°C)', fontsize=12)
    axes[0].legend(loc='upper left')
    axes[0].grid(True, linestyle='--', alpha=0.7)
    axes[0].tick_params(axis='x', rotation=45)
    
    for i, (t_max, t_min) in enumerate(zip(temps_max, temps_min)):
        axes[0].annotate(f'{t_max}°', (i, t_max), textcoords="offset points", 
                         xytext=(0, 10), ha='center', fontsize=9, color='#FF6B6B')
        axes[0].annotate(f'{t_min}°', (i, t_min), textcoords="offset points", 
                         xytext=(0, -15), ha='center', fontsize=9, color='#4ECDC4')
    
    # 右图：湿度柱状图
    bars = axes[1].bar(dates_display, humidity, color='#4ECDC4', edgecolor='#2C7873', linewidth=1.5)
    axes[1].set_title(f'{city_name} 未来7天湿度分布', fontsize=16, fontweight='bold')
    axes[1].set_xlabel('日期', fontsize=12)
    axes[1].set_ylabel('湿度 (%)', fontsize=12)
    axes[1].grid(True, axis='y', linestyle='--', alpha=0.7)
    axes[1].tick_params(axis='x', rotation=45)
    
    for bar in bars:
        height = bar.get_height()
        axes[1].annotate(f'{int(height)}%', 
                         xy=(bar.get_x() + bar.get_width() / 2, height),
                         xytext=(0, 5), textcoords="offset points",
                         ha='center', va='bottom', fontsize=10)
    
    plt.tight_layout()
    chart_filename = f'weather_{chart_num}.png'
    plt.savefig(chart_filename, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"图表已保存至 {chart_filename}")

def draw_comparison_chart(cities_data, chart_num):
    """绘制多城市平均温度对比柱状图"""
    cities = [item['name'] for item in cities_data]
    avg_temps = [item['avg_temp'] for item in cities_data]
    
    colors = ['#3498db' if t < 25 else '#f39c12' if t < 30 else '#e74c3c' for t in avg_temps]
    
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.bar(cities, avg_temps, color=colors, edgecolor='#2C3E50', linewidth=1.5)
    
    ax.set_title('各城市平均温度对比', fontsize=18, fontweight='bold', pad=20)
    ax.set_xlabel('城市', fontsize=14)
    ax.set_ylabel('平均温度 (°C)', fontsize=14)
    ax.grid(True, axis='y', linestyle='--', alpha=0.7)
    
    for bar in bars:
        height = bar.get_height()
        ax.annotate(f'{height:.1f}°', 
                     xy=(bar.get_x() + bar.get_width() / 2, height),
                     xytext=(0, 5), textcoords="offset points",
                     ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    plt.tight_layout()
    chart_filename = f'comparison_{chart_num}.png'
    plt.savefig(chart_filename, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"温度对比图已保存至 {chart_filename}")

def main():
    """主程序入口"""
    print("=" * 55)
    print("      天气预报查询工具 (Open-Meteo API)")
    print("      支持全国300+城市")
    print("=" * 55)
    
    print(f"\n已收录 {len(CITY_COORDS)} 个中国城市")
    print("提示：输入 '结束' 停止查询，输入 '列表' 查看所有城市")
    
    all_cities_data = []
    chart_count = 0
    
    while True:
        city_name = input("\n请输入要查询的城市名称: ").strip()
        
        if city_name == '结束':
            break
        
        if city_name == '列表':
            sorted_cities = sorted(CITY_COORDS.keys())
            print("\n所有支持的城市：")
            for i in range(0, len(sorted_cities), 10):
                print("、".join(sorted_cities[i:i+10]))
            continue
        
        coords = get_city_coords(city_name)
        if coords is None:
            print("暂不支持该城市，请重新输入。")
            suggestions = fuzzy_match_city(city_name)
            if suggestions:
                print(f"您是否想找：{'、'.join(suggestions[:5])}")
            continue
        
        lat, lon, pinyin = coords["lat"], coords["lon"], coords["pinyin"]
        print(f"\n正在获取 {city_name} 的天气数据...")
        
        forecast, status = get_7day_forecast(lat, lon)
        
        if status == "timeout":
            print("网络连接失败，请检查网络。")
            continue
        elif status == "network":
            print("网络连接失败，请检查网络。")
            continue
        elif status == "empty" or forecast is None:
            print("该城市暂无天气数据。")
            continue
        
        temps_max = [float(t) for t in forecast["temperature_2m_max"]]
        temps_min = [float(t) for t in forecast["temperature_2m_min"]]
        avg_temp = (sum(temps_max) + sum(temps_min)) / len(temps_max) / 2
        
        csv_file = save_to_csv(city_name, forecast)
        print(f"数据已保存到 {csv_file}")
        
        dates = [d.replace("2026-", "") for d in forecast["time"]]
        weather_texts = [WEATHER_CODES.get(code, f"代码{code}") for code in forecast["weather_code"]]
        
        print(f"\n{city_name} 未来7天天气预报：")
        print("-" * 50)
        print(f"{'日期':<10} {'最高温':<8} {'最低温':<8} {'湿度':<8} {'天气'}")
        print("-" * 50)
        for i in range(len(dates)):
            print(f"{dates[i]:<10} {temps_max[i]}°C    {temps_min[i]}°C    {forecast['relative_humidity_2m_mean'][i]}%     {weather_texts[i]}")
        print("-" * 50)
        print(f"平均温度：{avg_temp:.1f}°C")
        
        chart_count += 1
        draw_single_city_chart(city_name, forecast, chart_count)
        
        all_cities_data.append({
            'name': city_name,
            'avg_temp': avg_temp,
            'forecast': forecast
        })
    
    if all_cities_data:
        print(f"\n已查询 {len(all_cities_data)} 个城市")
        chart_count += 1
        draw_comparison_chart(all_cities_data, chart_count)
        print("\n查询完成！")
    else:
        print("\n未查询到任何城市数据。")

if __name__ == "__main__":
    main()
