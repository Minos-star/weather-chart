# -*- coding: utf-8 -*-
"""
天气数据API获取与可视化 - Open-Meteo版（免费无需注册）
支持全中国城市查询和多城市温度对比
"""

import requests
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
from datetime import datetime
from pathlib import Path

# 设置中文字体支持
matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS']
matplotlib.rcParams['axes.unicode_minus'] = False

# ========== 全国城市经纬度映射（按拼音排序，方便查找） ==========
CITY_COORDS = {
    # 一线城市
    "北京": (39.9042, 116.4074, "beijing"),
    "上海": (31.2304, 121.4737, "shanghai"),
    "广州": (23.1291, 113.2644, "guangzhou"),
    "深圳": (22.5431, 114.0579, "shenzhen"),
    
    # 新一线城市
    "成都": (30.5728, 104.0668, "chengdu"),
    "杭州": (30.2741, 120.1551, "hangzhou"),
    "重庆": (29.4316, 106.9123, "chongqing"),
    "武汉": (30.5928, 114.3055, "wuhan"),
    "西安": (34.3416, 108.9398, "xian"),
    "苏州": (31.2989, 120.5853, "suzhou"),
    "南京": (32.0603, 118.7969, "nanjing"),
    "天津": (39.3434, 117.3616, "tianjin"),
    "郑州": (34.7466, 113.6253, "zhengzhou"),
    "长沙": (28.2282, 112.9388, "changsha"),
    "东莞": (23.0489, 113.7447, "dongguan"),
    "沈阳": (41.8057, 123.4328, "shenyang"),
    "青岛": (36.0671, 120.3826, "qingdao"),
    "宁波": (29.8683, 121.5440, "ningbo"),
    "昆明": (25.0406, 102.7129, "kunming"),
    "大连": (38.9140, 121.6147, "dalian"),
    "济南": (36.6512, 116.6873, "jinan"),
    "泉州": (24.8740, 118.6756, "quanzhou"),
    "福州": (26.0753, 119.2965, "fuzhou"),
    "厦门": (24.4798, 118.0894, "xiamen"),
    "温州": (28.0006, 120.6994, "wenzhou"),
    
    # 二线城市
    "哈尔滨": (45.8038, 126.5350, "haerbin"),
    "石家庄": (38.0428, 114.5149, "shijiazhuang"),
    "长春": (43.8968, 125.3245, "changchun"),
    "南昌": (28.6820, 115.8579, "nanchang"),
    "贵阳": (26.6470, 106.6302, "guiyang"),
    "南宁": (22.8170, 108.3665, "nanning"),
    "太原": (37.8706, 112.5489, "taiyuan"),
    "惠州": (23.1115, 114.4157, "huizhou"),
    "珠海": (22.2710, 113.5767, "zhuhai"),
    "中山": (22.5176, 113.3926, "zhongshan"),
    "常州": (31.8112, 119.9740, "changzhou"),
    "徐州": (34.2044, 117.2859, "xuzhou"),
    "保定": (38.8738, 115.4647, "baoding"),
    "嘉兴": (30.7522, 120.7550, "jiaxing"),
    "烟台": (37.5365, 121.3914, "yantai"),
    "潍坊": (36.7068, 119.1619, "weifang"),
    "临沂": (35.1041, 118.3566, "linyi"),
    "洛阳": (34.6197, 112.4540, "luoyang"),
    "唐山": (39.6309, 118.1802, "tangshan"),
    "金华": (29.0789, 119.6478, "jinhua"),
    "漳州": (24.5134, 117.6474, "zhangzhou"),
    "台州": (28.6563, 121.4208, "taizhou"),
    "绍兴": (30.0304, 120.5801, "shaoxing"),
    "扬州": (32.3936, 119.4126, "yangzhou"),
    "盐城": (33.3496, 120.1633, "yancheng"),
    "海口": (20.0444, 110.3497, "haikou"),
    "乌鲁木齐": (43.8256, 87.6168, "wulumuqi"),
    "兰州": (36.0611, 103.8343, "lanzhou"),
    "银川": (38.4680, 106.2731, "yinchuan"),
    "西宁": (36.6232, 101.7782, "xining"),
    "拉萨": (29.6500, 91.1000, "lasa"),
    
    # 三线及以下城市
    "汕头": (23.3540, 116.6820, "shantou"),
    "江门": (22.5789, 113.0815, "jiangmen"),
    "湛江": (21.2707, 110.3594, "zhanjiang"),
    "揭阳": (23.5499, 116.3728, "jieyang"),
    "清远": (23.6820, 113.0560, "qingyuan"),
    "肇庆": (23.0469, 112.4654, "zhaoqing"),
    "茂名": (21.6629, 110.9254, "maoming"),
    "梅州": (24.2883, 116.1176, "meizhou"),
    "阳江": (21.8579, 111.9825, "yangjiang"),
    "韶关": (24.8108, 113.5975, "shaoguan"),
    "株洲": (27.8407, 113.1340, "zhuzhou"),
    "衡阳": (26.8936, 112.5720, "hengyang"),
    "岳阳": (29.3571, 113.1286, "yueyang"),
    "郴州": (25.7706, 113.0149, "chenzhou"),
    "常德": (29.0319, 111.6985, "changde"),
    "怀化": (27.5494, 110.0010, "huaihua"),
    "邵阳": (27.2389, 111.4674, "shaoyang"),
    "娄底": (27.6980, 111.9931, "loudi"),
    "益阳": (28.5539, 112.3550, "yiyang"),
    "永州": (26.4205, 111.6130, "yongzhou"),
    "张家界": (29.1248, 110.4795, "zhangjiajie"),
    "吉首": (28.2998, 109.7381, "jishou"),
    "芜湖": (31.3529, 118.4330, "wuhu"),
    "蚌埠": (32.9169, 117.3890, "bengbu"),
    "淮南": (32.6259, 116.9997, "huainan"),
    "马鞍山": (31.6702, 118.5070, "maanshan"),
    "淮北": (33.9557, 116.7980, "huaibei"),
    "铜陵": (30.9409, 117.8120, "tongling"),
    "安庆": (30.5431, 117.0634, "anqing"),
    "黄山": (29.7147, 118.3380, "huangshan"),
    "滁州": (32.3017, 118.3170, "chuzhou"),
    "阜阳": (32.8898, 115.8140, "fuyang"),
    "宿州": (33.6460, 116.9640, "suzhou_anhui"),
    "六安": (31.7348, 116.5080, "liuan"),
    "亳州": (33.8446, 115.7780, "bozhou"),
    "池州": (30.6644, 117.4910, "chizhou"),
    "宣城": (30.9407, 118.7590, "xuancheng"),
    "莆田": (25.4540, 119.0078, "putian"),
    "三明": (26.2654, 117.6389, "sanming"),
    "南平": (26.6416, 118.1780, "nanping"),
    "龙岩": (25.0752, 117.0170, "longyan"),
    "宁德": (26.6657, 119.5478, "ningde"),
    "景德镇": (29.2688, 117.1784, "jingdezhen"),
    "萍乡": (27.6228, 113.8544, "pingxiang"),
    "九江": (29.7049, 116.0018, "jiujiang"),
    "赣州": (25.8290, 114.9350, "ganzhou"),
    "鹰潭": (28.2602, 117.0694, "yingtan"),
    "抚州": (27.9494, 116.3580, "fuzhou_jiangxi"),
    "上饶": (28.4550, 117.9433, "shangrao"),
    "威海": (37.5132, 122.1205, "weihai"),
    "淄博": (36.8131, 118.0548, "zibo"),
    "枣庄": (34.8107, 117.3239, "zaozhuang"),
    "日照": (35.4164, 119.5269, "rizhao"),
    "莱芜": (36.2144, 117.6597, "laiwu"),
    "菏泽": (35.2330, 115.4412, "heze"),
    "滨州": (37.3816, 118.0193, "binzhou"),
    "德州": (37.4356, 116.3071, "dezhou"),
    "聊城": (36.4569, 115.9853, "liaocheng"),
    "泰安": (36.1949, 117.0892, "taian"),
    "济宁": (35.4147, 116.5871, "jining"),
    "东营": (37.4346, 118.6747, "dongying"),
    "泰州": (32.4559, 119.9230, "taizhou_jiangsu"),
    "镇江": (32.1877, 119.4250, "zhenjiang"),
    "南通": (31.9831, 120.8930, "nantong"),
    "连云港": (34.5967, 119.2220, "lianyungang"),
    "淮安": (33.5517, 119.0150, "huaian"),
    "宿迁": (33.9633, 118.2752, "suqian"),
    "开封": (34.7972, 114.3074, "kaifeng"),
    "新乡": (35.3030, 113.9268, "xinxiang"),
    "许昌": (34.0359, 113.8526, "xuchang"),
    "平顶山": (33.7661, 113.1925, "pingdingshan"),
    "安阳": (36.0960, 114.3929, "anyang"),
    "焦作": (35.2159, 113.2418, "jiaozuo"),
    "鹤壁": (35.7478, 114.2971, "hebi"),
    "濮阳": (35.7616, 115.0298, "puyang"),
    "三门峡": (34.7726, 111.1941, "sanmenxia"),
    "南阳": (32.9908, 112.5283, "nanyang"),
    "商丘": (34.4147, 115.6563, "shangqiu"),
    "信阳": (32.1469, 114.0913, "xinyang"),
    "周口": (33.6237, 114.6418, "zhoukou"),
    "驻马店": (33.0111, 114.0244, "zhumadian"),
    "漯河": (33.5812, 114.0164, "luohe"),
    "开封": (34.7972, 114.3074, "kaifeng"),
    "十堰": (32.6291, 110.7980, "shiyan"),
    "宜昌": (30.6918, 111.2868, "yichang"),
    "襄阳": (32.0091, 112.1226, "xiangyang"),
    "荆州": (30.3340, 112.2400, "jingzhou"),
    "荆门": (31.0354, 112.2041, "jingmen"),
    "孝感": (30.9264, 113.9169, "xiaogan"),
    "黄冈": (30.4534, 114.8725, "huanggang"),
    "咸宁": (29.8415, 114.3224, "xianning"),
    "随州": (31.6902, 113.3824, "suizhou"),
    "恩施": (30.2720, 109.4880, "enshi"),
    "鄂州": (30.3916, 114.8946, "ezhou"),
    "黄石": (30.1996, 115.0389, "huangshi"),
    "宜春": (27.8136, 114.4163, "yichun_jiangxi"),
    "上饶": (28.4550, 117.9433, "shangrao"),
    "宜宾": (28.7519, 104.6417, "yibin"),
    "绵阳": (31.4675, 104.6796, "mianyang"),
    "南充": (30.8373, 106.1107, "nanchong"),
    "达州": (31.2095, 107.4680, "dazhou"),
    "泸州": (28.8717, 105.4423, "luzhou"),
    "德阳": (31.1270, 104.3979, "deyang"),
    "广元": (32.4355, 105.8430, "guangyuan"),
    "遂宁": (30.5131, 105.5929, "suining"),
    "内江": (29.5801, 105.0583, "neijiang"),
    "乐山": (29.5521, 103.7660, "leshan"),
    "资阳": (30.1221, 104.6275, "ziyang"),
    "眉山": (30.0754, 103.8483, "meishan"),
    "雅安": (29.9805, 103.0010, "yaan"),
    "广安": (30.4563, 106.6336, "guangan"),
    "巴中": (31.8672, 106.7473, "bazhong"),
    "自贡": (29.3528, 104.7786, "zigong"),
    "攀枝花": (26.5820, 101.7180, "panzhihua"),
    "遵义": (27.7255, 106.9272, "zunyi"),
    "六盘水": (26.5924, 104.8300, "liupanshui"),
    "安顺": (26.2530, 105.9476, "anshun"),
    "毕节": (27.3017, 105.2833, "bijie"),
    "铜仁": (27.7184, 109.1899, "tongren"),
    "黔西南": (25.0880, 104.9060, "qianxinan"),
    "黔东南": (26.5835, 107.9829, "qiandongnan"),
    "黔南": (26.2582, 107.5233, "qiannan"),
    "曲靖": (25.4900, 103.7962, "qujing"),
    "玉溪": (24.3518, 102.5456, "yuxi"),
    "保山": (25.1120, 99.1671, "baoshan"),
    "昭通": (27.3439, 103.7172, "zhaotong"),
    "丽江": (26.8750, 100.2290, "lijiang"),
    "普洱": (22.8254, 100.9660, "puer"),
    "临沧": (23.8866, 100.0869, "lincang"),
    "楚雄": (25.0320, 101.5280, "chuxiong"),
    "红河": (23.3638, 103.7683, "honghe"),
    "文山": (23.3695, 104.2150, "wenshan"),
    "西双版纳": (22.0076, 100.7968, "xishuangbanna"),
    "大理": (25.6065, 100.2675, "dali"),
    "德宏": (24.4333, 98.5853, "dehong"),
    "怒江": (25.8177, 98.8543, "nujiang"),
    "迪庆": (27.8190, 99.7063, "diqing"),
    "柳州": (24.3263, 109.4285, "liuzhou"),
    "桂林": (25.2738, 110.2996, "guilin"),
    "梧州": (23.4769, 111.2790, "wuzhou"),
    "北海": (21.4734, 109.1192, "beihai"),
    "防城港": (21.6175, 108.3536, "fangchenggang"),
    "钦州": (21.9812, 108.6542, "qinzhou"),
    "贵港": (23.1113, 109.5988, "guigang"),
    "玉林": (22.6540, 110.1804, "yulin_guangxi"),
    "百色": (23.9020, 106.6182, "baise"),
    "贺州": (24.4048, 111.5669, "hezhou"),
    "河池": (24.6929, 108.0853, "hechi"),
    "来宾": (23.7500, 109.2215, "laibin"),
    "崇左": (22.3769, 107.3650, "chongzuo"),
    "三亚": (18.2528, 109.5117, "sanya"),
    "三沙": (16.8333, 112.3333, "sansha"),
    "儋州": (19.5175, 109.5808, "danzhou"),
    "宝鸡": (34.3618, 107.2372, "baoji"),
    "咸阳": (34.3297, 108.7091, "xianyang"),
    "渭南": (34.4994, 109.5099, "weinan"),
    "铜川": (34.8965, 108.9450, "tongchuan"),
    "延安": (36.5853, 109.4898, "yanan"),
    "汉中": (33.0672, 107.0230, "hanzhong"),
    "榆林": (38.2852, 109.7348, "yulin_shaanxi"),
    "安康": (32.6856, 109.0290, "ankang"),
    "商洛": (33.8704, 109.9404, "shangluo"),
    "天水": (34.5809, 105.7244, "tianshui"),
    "武威": (37.9283, 102.6371, "wuwei"),
    "张掖": (38.9260, 100.4490, "zhangye"),
    "平凉": (35.5428, 106.6652, "pingliang"),
    "酒泉": (39.7326, 98.4943, "jiuquan"),
    "庆阳": (35.7341, 107.6385, "qingyang"),
    "定西": (35.5804, 104.6260, "dingxi"),
    "陇南": (33.3886, 104.9217, "longnan"),
    "临夏": (35.6011, 103.2103, "linxia"),
    "甘南": (34.9833, 102.9110, "gannan"),
    "嘉峪关": (39.8026, 98.2773, "jiayuguan"),
    "金昌": (38.5206, 102.1882, "jinchang"),
    "白银": (36.5449, 104.1386, "baiyin"),
    "海东": (36.5027, 102.1030, "haidong"),
    "海南藏族自治州": (36.2867, 100.6198, "hainan_zangzu"),
    "海西蒙古族藏族自治州": (37.3737, 97.3702, "haixi_mengguzu"),
    "海北藏族自治州": (36.9544, 100.9008, "haibei_zangzu"),
    "黄南藏族自治州": (35.5194, 102.0153, "huangnan_zangzu"),
    "果洛藏族自治州": (34.4713, 100.2447, "guoluo_zangzu"),
    "玉树藏族自治州": (33.0043, 97.0067, "yushu_zangzu"),
    "石嘴山": (39.0193, 106.3832, "shizuishan"),
    "吴忠": (37.9976, 106.1990, "wuzhong"),
    "固原": (36.0042, 106.2420, "guyuan"),
    "中卫": (37.5146, 105.1966, "zhongwei"),
    "克拉玛依": (45.5798, 84.8892, "kelamayi"),
    "吐鲁番": (42.9473, 89.1900, "tulufan"),
    "哈密": (42.8332, 93.5151, "hami"),
    "昌吉回族自治州": (44.0116, 87.3080, "changji_huizu"),
    "博尔塔拉蒙古自治州": (44.9033, 82.0748, "boertala_menggu"),
    "巴音郭楞蒙古自治州": (41.7640, 86.1450, "bayinguoleng_menggu"),
    "阿克苏地区": (41.1673, 80.2608, "akesu_diqu"),
    "克孜勒苏柯尔克孜自治州": (39.7144, 76.1684, "kezilesu_keerkezi"),
    "喀什地区": (39.4677, 75.9894, "kashi_diqu"),
    "和田地区": (37.1108, 79.9253, "hetian_diqu"),
    "伊犁哈萨克自治州": (43.9219, 81.3175, "yili_hasake"),
    "塔城地区": (46.7464, 82.9812, "tacheng_diqu"),
    "阿勒泰地区": (47.8486, 88.1396, "aletai_diqu"),
    "石河子": (44.3061, 86.0808, "shihezi"),
    "阿拉尔": (40.5487, 81.2800, "alaer"),
    "图木舒克": (39.8670, 79.0739, "tumx"),
    "五家渠": (44.1676, 87.5430, "wujiaqu"),
    "北屯": (47.3532, 87.8242, "beitun"),
    "铁门关": (41.8271, 85.6719, "tiemenguan"),
    "双河": (44.8402, 82.3536, "shuanghe"),
    "可克达拉": (43.9459, 80.9979, "kekedala"),
    "昆玉": (37.2074, 79.2875, "kunyu"),
    "胡杨河": (44.6930, 84.8281, "huyanghe"),
    "日喀则": (29.2678, 88.8808, "rikaze"),
    "昌都": (31.1369, 97.1784, "changdu"),
    "林芝": (29.6486, 94.3624, "linzhi"),
    "山南": (29.2379, 91.7665, "shannan"),
    "那曲": (31.4766, 92.0514, "naqu"),
    "阿里地区": (32.5000, 80.1054, "ali_diqu"),
}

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
    for name, coords in CITY_COORDS.items():
        if city_name == name:
            return coords
    return None

def fuzzy_match_city(input_name):
    """模糊匹配城市名"""
    input_lower = input_name.lower()
    matches = []
    for name in CITY_COORDS.keys():
        if input_name in name or name in input_name:
            matches.append(name)
        elif len(input_name) >= 2:
            for char in input_name:
                if char in name:
                    matches.append(name)
                    break
    return list(set(matches))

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
    city_pinyin = None
    for name, coords in CITY_COORDS.items():
        if name == city_name:
            city_pinyin = coords[2]
            break
    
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
        
        LATITUDE, LONGITUDE, CITY_PINYIN = coords
        print(f"\n正在获取 {city_name} 的天气数据...")
        
        forecast, status = get_7day_forecast(LATITUDE, LONGITUDE)
        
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
