# MPDI - 多光谱植被干旱指数 (Multi-spectral Plant Drought Index)

基于遥感影像计算多光谱植被干旱指数的Python工具包，用于监测植被干旱状况和水分胁迫。

## 功能特性

- 多光谱植被干旱指数(MPDI)计算
- 支持多种遥感数据源
- 植被水分胁迫监测
- 干旱程度分级评估
- 时间序列干旱变化分析
- 空间分布可视化

## 文件说明

### 核心模块
- `cal_mpdi.py` - MPDI计算主模块
- `cal_mpdi_part1.py` - MPDI计算第一部分
- `cal_mpdi_part1_Ms.py` - MPDI计算第一部分（多尺度版本）
- `cal_mpdi_part2.py` - MPDI计算第二部分

## 算法原理

### MPDI指数定义
多光谱植被干旱指数(MPDI)是一种基于多个光谱波段的植被水分状况指标：

```
MPDI = (NIR - SWIR1) / (NIR + SWIR1) × (1 + L)
```

其中：
- NIR: 近红外波段反射率
- SWIR1: 短波红外1波段反射率  
- L: 土壤调节因子

### 改进算法
本工具包还实现了多种改进的MPDI算法：

1. **多尺度MPDI (Multi-scale MPDI)**
   - 考虑不同空间尺度的植被特征
   - 提高干旱检测精度

2. **时间序列MPDI**
   - 基于时间序列数据的干旱趋势分析
   - 异常检测和预警

3. **复合MPDI**
   - 结合多个光谱指数的综合评估
   - 提高干旱监测可靠性

## 使用方法

### 基本MPDI计算
```python
from cal_mpdi import calculate_mpdi

# 计算MPDI指数
mpdi_result = calculate_mpdi(
    nir_band="path/to/nir_band.tif",
    swir1_band="path/to/swir1_band.tif",
    output_path="mpdi_result.tif"
)
```

### 多尺度MPDI计算
```python
from cal_mpdi_part1_Ms import calculate_multiscale_mpdi

# 多尺度MPDI计算
ms_mpdi = calculate_multiscale_mpdi(
    input_image="path/to/multispectral_image.tif",
    scales=[3, 5, 7],  # 不同的窗口尺度
    output_path="multiscale_mpdi.tif"
)
```

### 分步处理
```python
from cal_mpdi_part1 import process_part1
from cal_mpdi_part2 import process_part2

# 第一步：预处理和初步计算
intermediate_result = process_part1(
    input_data="path/to/satellite_image.tif",
    shapefile="path/to/study_area.shp"
)

# 第二步：最终MPDI计算
final_mpdi = process_part2(
    intermediate_data=intermediate_result,
    output_path="final_mpdi.tif"
)
```

### 批量处理
```python
import os
from cal_mpdi import batch_process_mpdi

# 批量处理多个影像
input_folder = "path/to/input_images/"
output_folder = "path/to/output_results/"

results = batch_process_mpdi(
    input_folder=input_folder,
    output_folder=output_folder,
    file_pattern="*.tif"
)
```

## 支持的数据源

### 卫星数据
- **Landsat系列**: Landsat 5/7/8/9
- **Sentinel-2**: 多光谱成像仪数据
- **MODIS**: Terra/Aqua MODIS数据
- **其他多光谱数据**: 支持标准GeoTIFF格式

### 所需波段
- **近红外波段 (NIR)**: 0.76-0.90 μm
- **短波红外1 (SWIR1)**: 1.55-1.75 μm
- **可选红光波段 (Red)**: 0.63-0.69 μm（用于植被掩膜）

## 输出结果

- MPDI指数分布图 (GeoTIFF格式)
- 干旱等级分类图 (GeoTIFF格式)
- 统计分析报告 (CSV格式)
- 可视化图表 (PNG格式)
- 时间序列分析结果

## 干旱等级分类

基于MPDI值的干旱等级划分：

| MPDI范围 | 干旱等级 | 描述 |
|----------|----------|------|
| > 0.6    | 无干旱   | 植被水分充足 |
| 0.4-0.6  | 轻度干旱 | 植被轻微水分胁迫 |
| 0.2-0.4  | 中度干旱 | 植被明显水分胁迫 |
| 0.0-0.2  | 重度干旱 | 植被严重水分胁迫 |
| < 0.0    | 极度干旱 | 植被极度缺水 |

## 技术特点

- **高精度算法**: 基于成熟的光谱指数理论
- **多尺度分析**: 支持不同空间尺度的分析
- **并行处理**: 支持多进程并行计算
- **内存优化**: 大数据量的内存高效处理
- **质量控制**: 内置云检测和质量标记

## 应用场景

- 农业干旱监测
- 森林火险评估
- 生态环境监测
- 水资源管理
- 气候变化研究
- 灾害预警系统

## 依赖包

- rasterio
- numpy
- geopandas
- pandas
- scipy
- shapely
- contourpy
- multiprocessing

## 安装依赖

```bash
pip install rasterio numpy geopandas pandas scipy shapely contourpy
```

## 性能优化

- 使用多进程并行处理提高计算效率
- 内存映射技术处理大文件
- 分块处理避免内存溢出
- 优化的算法实现减少计算时间

## 许可证

MIT License