# 中国统计数据 CLI

中国统计数据查询命令行工具。

## 安装

```bash
pip install requests
```

## 使用方法

```bash
# 搜索数据目录
python chinastats-cli.py <关键词>

# 搜索并获取数据（表格形式）
python chinastats-cli.py <关键词> --get
python chinastats-cli.py <关键词> -g

# 输出 CSV 格式
python chinastats-cli.py <关键词> --csv
python chinastats-cli.py <关键词> -c
```

## 示例

```bash
# 查询国内生产总值
python chinastats-cli.py 国内生产总值 -g
```
![示例](gdp.png)

```bash
# 查询人口数据
python chinastats-cli.py 总人口 -g
```
![示例](pop.png)

## 数据来源

国家统计局 (data.stats.gov.cn)
