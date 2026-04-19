from typing import List, Dict


def get_prompt_templates() -> List[Dict]:
    return [
        {"title": "完成项目报告", "description": "整理数据分析和图表展示部分", "category": "工作", "quadrant": 1},
        {"title": "学习Python高级特性", "description": "生成器、协程、类型提示与数据类", "category": "学习", "quadrant": 2},
        {"title": "准备会议材料", "description": "汇总下周项目周会PPT", "category": "工作", "quadrant": 2},
        {"title": "购买生活用品", "description": "牙膏纸巾米油等日用品", "category": "生活", "quadrant": 3},
        {"title": "整理电脑文件", "description": "清理下载目录与桌面文档", "category": "健康", "quadrant": 4},
        {"title": "打羽毛球", "description": "晚间活动，注意热身拉伸", "category": "健康", "quadrant": 2},
    ]
