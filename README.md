# zgc-app

> PR 门禁验证：此文件包含一次无业务影响的微小改动用于触发 PR 流水线测试

## 运行
1. 安装依赖  
   `python -m pip install -r requirements.txt`
2. 启动应用  
   `python -m streamlit run app.py`

## 测试
1. pytest  
   `python -m pytest`
2. unittest  
   `python -m unittest discover -s tests`

## 结构
```
zgc-app/
├─ app.py
├─ service.py
├─ task_manager.py
├─ tests/
│  ├─ __init__.py
│  └─ unit/
│     ├─ __init__.py
│     ├─ test_app_pytest.py
│     └─ test_app_unittest.py
├─ requirements.txt
├─ pytest.ini
└─ .gitignore
```

