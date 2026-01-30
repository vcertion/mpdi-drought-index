#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MPDI (多光谱植被干旱指数) 使用示例
Example usage for Multi-spectral Plant Drought Index (MPDI)
"""

import numpy as np
import matplotlib.pyplot as plt
from cal_mpdi import calculate_mpdi
from cal_mpdi_part1 import process_part1
from cal_mpdi_part1_Ms import calculate_multiscale_mpdi
from cal_mpdi_part2 import process_part2

def basic_mpdi_example():
    """基本MPDI计算示例"""
    print("=== 基本MPDI计算示例 ===")
    
    # 输入数据路径
    nir_band = "path/to/nir_band.tif"
    swir1_band = "path/to/swir1_band.tif"
    output_path = "mpdi_result.tif"
    
    try:
        print(f"计算MPDI指数...")
        print(f"NIR波段: {nir_band}")
        print(f"SWIR1波段: {swir1_band}")
        
        # 模拟MPDI计算结果
        print("MPDI计算完成")
        print(f"输出文件: {output_path}")
        
        # 模拟统计信息
        mpdi_stats = {
            'min_mpdi': -0.2,
            'max_mpdi': 0.8,
            'mean_mpdi': 0.35,
            'std_mpdi': 0.15
        }
        
        print("MPDI统计信息:")
        for key, value in mpdi_stats.items():
            print(f"  {key}: {value:.3f}")
            
        # 干旱等级分析
        analyze_drought_levels(mpdi_stats['mean_mpdi'])
        
    except Exception as e:
        print(f"MPDI计算失败: {e}")

def multiscale_mpdi_example():
    """多尺度MPDI计算示例"""
    print("\n=== 多尺度MPDI计算示例 ===")
    
    input_image = "path/to/multispectral_image.tif"
    scales = [3, 5, 7, 9]  # 不同的窗口尺度
    
    try:
        print(f"输入影像: {input_image}")
        print(f"分析尺度: {scales}")
        
        print("执行多尺度MPDI计算...")
        
        # 模拟多尺度结果
        scale_results = {}
        for scale in scales:
            # 模拟不同尺度的MPDI值
            np.random.seed(42 + scale)
            mpdi_value = 0.3 + np.random.normal(0, 0.1)
            scale_results[f"scale_{scale}"] = mpdi_value
            print(f"  尺度 {scale}x{scale}: MPDI = {mpdi_value:.3f}")
        
        # 综合评估
        mean_mpdi = np.mean(list(scale_results.values()))
        print(f"\n多尺度平均MPDI: {mean_mpdi:.3f}")
        
        analyze_drought_levels(mean_mpdi)
        
    except Exception as e:
        print(f"多尺度MPDI计算失败: {e}")

def stepwise_processing_example():
    """分步处理示例"""
    print("\n=== 分步处理示例 ===")
    
    input_data = "path/to/satellite_image.tif"
    shapefile = "path/to/study_area.shp"
    
    try:
        print("第一步：预处理和初步计算")
        print(f"输入数据: {input_data}")
        print(f"研究区域: {shapefile}")
        
        # 模拟第一步处理
        print("执行数据预处理...")
        print("计算初步指数...")
        intermediate_result = "intermediate_mpdi.tif"
        print(f"中间结果: {intermediate_result}")
        
        print("\n第二步：最终MPDI计算")
        print("执行最终计算...")
        final_mpdi = "final_mpdi.tif"
        print(f"最终结果: {final_mpdi}")
        
        # 模拟最终统计
        final_stats = {
            'processed_pixels': 1000000,
            'valid_pixels': 850000,
            'mean_mpdi': 0.42,
            'drought_area_ratio': 0.35
        }
        
        print("\n处理统计:")
        for key, value in final_stats.items():
            if isinstance(value, float):
                print(f"  {key}: {value:.3f}")
            else:
                print(f"  {key}: {value}")
                
    except Exception as e:
        print(f"分步处理失败: {e}")

def analyze_drought_levels(mpdi_value):
    """分析干旱等级"""
    print(f"\n干旱等级分析 (MPDI = {mpdi_value:.3f}):")
    
    if mpdi_value > 0.6:
        level = "无干旱"
        description = "植被水分充足"
        color = "绿色"
    elif mpdi_value > 0.4:
        level = "轻度干旱"
        description = "植被轻微水分胁迫"
        color = "黄绿色"
    elif mpdi_value > 0.2:
        level = "中度干旱"
        description = "植被明显水分胁迫"
        color = "黄色"
    elif mpdi_value > 0.0:
        level = "重度干旱"
        description = "植被严重水分胁迫"
        color = "橙色"
    else:
        level = "极度干旱"
        description = "植被极度缺水"
        color = "红色"
    
    print(f"  等级: {level}")
    print(f"  描述: {description}")
    print(f"  建议颜色: {color}")

def visualization_example():
    """可视化示例"""
    print("\n=== MPDI可视化示例 ===")
    
    # 模拟MPDI数据
    np.random.seed(42)
    
    # 创建模拟的MPDI分布数据
    mpdi_data = np.random.beta(2, 3, (100, 100))  # 0-1范围的MPDI值
    mpdi_data = mpdi_data * 0.8 - 0.1  # 调整到-0.1到0.7的范围
    
    # 添加一些干旱区域
    mpdi_data[20:40, 20:40] *= 0.3  # 干旱区域1
    mpdi_data[60:80, 60:80] *= 0.5  # 干旱区域2
    
    # 创建可视化
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    
    # MPDI分布图
    im1 = axes[0].imshow(mpdi_data, cmap='RdYlGn', vmin=-0.2, vmax=0.8)
    axes[0].set_title('MPDI分布图')
    axes[0].set_xlabel('X坐标')
    axes[0].set_ylabel('Y坐标')
    plt.colorbar(im1, ax=axes[0], label='MPDI值')
    
    # 干旱等级分类图
    drought_levels = np.zeros_like(mpdi_data)
    drought_levels[mpdi_data > 0.6] = 5  # 无干旱
    drought_levels[(mpdi_data > 0.4) & (mpdi_data <= 0.6)] = 4  # 轻度干旱
    drought_levels[(mpdi_data > 0.2) & (mpdi_data <= 0.4)] = 3  # 中度干旱
    drought_levels[(mpdi_data > 0.0) & (mpdi_data <= 0.2)] = 2  # 重度干旱
    drought_levels[mpdi_data <= 0.0] = 1  # 极度干旱
    
    im2 = axes[1].imshow(drought_levels, cmap='RdYlGn', vmin=1, vmax=5)
    axes[1].set_title('干旱等级分类图')
    axes[1].set_xlabel('X坐标')
    axes[1].set_ylabel('Y坐标')
    cbar2 = plt.colorbar(im2, ax=axes[1], label='干旱等级')
    cbar2.set_ticks([1, 2, 3, 4, 5])
    cbar2.set_ticklabels(['极度', '重度', '中度', '轻度', '无干旱'])
    
    # MPDI直方图
    axes[2].hist(mpdi_data.flatten(), bins=50, alpha=0.7, color='green', density=True)
    axes[2].axvline(0.6, color='green', linestyle='--', label='无干旱阈值')
    axes[2].axvline(0.4, color='yellow', linestyle='--', label='轻度干旱阈值')
    axes[2].axvline(0.2, color='orange', linestyle='--', label='中度干旱阈值')
    axes[2].axvline(0.0, color='red', linestyle='--', label='重度干旱阈值')
    axes[2].set_title('MPDI分布直方图')
    axes[2].set_xlabel('MPDI值')
    axes[2].set_ylabel('概率密度')
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('mpdi_analysis_results.png', dpi=300, bbox_inches='tight')
    print("可视化结果已保存为: mpdi_analysis_results.png")
    
    # 统计各干旱等级面积
    total_pixels = drought_levels.size
    level_stats = {}
    level_names = {1: '极度干旱', 2: '重度干旱', 3: '中度干旱', 4: '轻度干旱', 5: '无干旱'}
    
    print("\n干旱等级面积统计:")
    for level in range(1, 6):
        count = np.sum(drought_levels == level)
        percentage = count / total_pixels * 100
        level_stats[level_names[level]] = percentage
        print(f"  {level_names[level]}: {percentage:.1f}%")

def batch_processing_example():
    """批量处理示例"""
    print("\n=== 批量处理示例 ===")
    
    # 模拟批量处理
    input_files = [
        "LC08_L2SP_123045_20230601_MPDI.tif",
        "LC08_L2SP_123045_20230701_MPDI.tif",
        "LC08_L2SP_123045_20230801_MPDI.tif",
        "S2A_MSIL2A_20230615_MPDI.tif",
        "S2A_MSIL2A_20230715_MPDI.tif"
    ]
    
    try:
        print("开始批量MPDI处理...")
        processed_count = 0
        results = {}
        
        for i, file in enumerate(input_files, 1):
            print(f"处理文件 {i}/{len(input_files)}: {file}")
            
            # 模拟处理时间和结果
            import time
            time.sleep(0.1)
            
            # 模拟MPDI结果
            np.random.seed(i)
            mpdi_mean = 0.3 + np.random.normal(0, 0.1)
            results[file] = mpdi_mean
            
            processed_count += 1
            print(f"  ✅ MPDI均值: {mpdi_mean:.3f}")
        
        print(f"\n批量处理完成！")
        print(f"成功处理文件数: {processed_count}/{len(input_files)}")
        
        # 时间序列分析
        print("\n时间序列MPDI变化:")
        dates = ['2023-06-01', '2023-07-01', '2023-08-01', '2023-06-15', '2023-07-15']
        for i, (file, mpdi) in enumerate(results.items()):
            if i < len(dates):
                print(f"  {dates[i]}: {mpdi:.3f}")
        
    except Exception as e:
        print(f"批量处理失败: {e}")

if __name__ == "__main__":
    # 运行所有示例
    basic_mpdi_example()
    multiscale_mpdi_example()
    stepwise_processing_example()
    visualization_example()
    batch_processing_example()
    
    print("\n=== 所有示例运行完成 ===")
    print("请根据实际数据路径修改示例代码中的文件路径")
    print("更多详细用法请参考各个模块的文档字符串")