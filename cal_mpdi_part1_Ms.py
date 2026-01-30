import rasterio
import numpy as np
import geopandas as gpd
import pandas as pd
from contourpy import max_threads
from rasterio.features import shapes
from rasterio.rio.options import output_opt
from shapely.geometry import shape
import os
import sys
from scipy import stats
from rasterio.mask import mask
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.merge import merge
from datetime import datetime


def clip_with_shapefile(raster_data, raster_profile, shapefile_path):
    # 读取SHP文件
    gdf = gpd.read_file(shapefile_path)

    # 确保坐标系统一致
    if gdf.crs != raster_profile['crs']:
        print(f"警告：SHP文件坐标系统({gdf.crs})与栅格数据坐标系统({raster_profile['crs']})不一致")
        print("正在转换坐标系统...")
        gdf = gdf.to_crs(raster_profile['crs'])

    # 获取几何形状
    shapes_geom = [shape(geom) for geom in gdf.geometry]

    # 创建一个临时的rasterio数据集用于裁剪
    with rasterio.io.MemoryFile() as memfile:
        with memfile.open(**raster_profile) as temp_dataset:
            temp_dataset.write(raster_data)

            # 裁剪栅格数据
            clipped_data, clipped_transform = mask(
                temp_dataset,
                shapes_geom,
                crop=True,
                nodata=raster_profile['nodata']
            )
    # 更新元数据
    clipped_profile = raster_profile.copy()
    clipped_profile.update({
        'height': clipped_data.shape[1],
        'width': clipped_data.shape[2],
        'transform': clipped_transform
    })

    return clipped_data, clipped_profile


def cal_MPDI(input_tif, output_path, M, shpfile_path, max_thread, min_thread):
    baseName = os.path.basename(input_tif).split('.t')[0]

    output_tif = os.path.join(output_path, str(M),'P3_MPDI', baseName + '_mpdi.tif')
    output_ndvi = os.path.join(output_path, str(M), 'P1_NDVI', baseName + '_ndvi.tif')
    output_fv = os.path.join(output_path, str(M), 'P2_FV', baseName + '_fv.tif')
    output_clipped = os.path.join(output_path, str(M), 'P4_MPDI_clipped', baseName + '_mpdi_clipped.tif')

    os.makedirs(os.path.dirname(output_tif), exist_ok=True)
    if not os.path.exists(os.path.dirname(output_tif)):
        os.mkdir(os.path.dirname(output_tif))
    if not os.path.exists(os.path.dirname(output_ndvi)):
        os.mkdir(os.path.dirname(output_ndvi))
    if not os.path.exists(os.path.dirname(output_fv)):
        os.mkdir(os.path.dirname(output_fv))
    os.makedirs(os.path.dirname(output_clipped), exist_ok=True)

    # 打开输入文件
    with rasterio.open(input_tif) as src:
        # 读取数据
        data = src.read()
        profile = src.profile

        if src.nodata is not None:
            data = np.where(data == src.nodata, np.nan, data)

        red = data[2].astype(float)  # 红色光波段
        nir = data[3].astype(float)  # 近红外波段

        # 计算 NDvI
        ndvi = (nir - red) / (red + nir + 1e-10)  # 避免除以零

        fv = 1 - (((np.nanmax(ndvi) - ndvi) / np.nanmax(ndvi)) ** 0.6175)

        mpdi = (red / 10000 + M * nir / 10000 - fv * (
                np.where(red <= 1000, 1, 0) + np.where(nir <= 5000, 1, 0) * M)) / (
                       (1 - fv) * np.sqrt(1 + np.power(M, 2)) + 1e-10)

        # 更新元数据
        profile.update(
            dtype=rasterio.float32,
            count=1,
            nodata=np.nan
        )

        # 保存结果
        with rasterio.open(output_ndvi, 'w', **profile) as dst:
            dst.write(ndvi.astype(float), 1)
        with rasterio.open(output_fv, 'w', **profile) as dst:
            dst.write(fv.astype(float), 1)
        with rasterio.open(output_tif, 'w', **profile) as dst:
            dst.write(mpdi.astype(float), 1)
        print(f"{baseName}计算完成，结果保存至: {output_tif}")

        if shpfile_path and os.path.exists(shpfile_path):

            print(f"\n正在使用SHP文件进行裁剪: {shapefile_path}")

            mpdi_clipped, profile_clipped = clip_with_shapefile(
                mpdi.astype(np.float32).reshape(1, mpdi.shape[0], mpdi.shape[1]),
                profile,
                shapefile_path
            )
            mpdi_clipped_2d = mpdi_clipped[0]
            with rasterio.open(output_clipped, 'w', **profile_clipped) as dst:
                dst.write(mpdi_clipped_2d, 1)

        else:
            print("未提供SHP文件，跳过裁剪步骤")
            mpdi_clipped_2d = mpdi
            profile_clipped = profile

        return os.path.dirname(output_clipped)


def Merge_MPDI_Tif(output_path, M):
    tif_files = []
    MPDI_Clipped_Path = os.path.join(output_path, str(M), 'P4_MPDI_clipped')
    for tif_file in os.listdir(MPDI_Clipped_Path):
        if tif_file.endswith('_clipped.tif'):
            tif_files.append(os.path.join(MPDI_Clipped_Path, tif_file))

    if len(tif_files) == 0:
        print("未找到裁剪后的MPDI影像文件")
        return

    src_files = []
    for tif_file in tif_files:
        src = rasterio.open(tif_file)
        src_files.append(src)

    if len(src_files) == 0:
        print("没有成功加载任何影像文件")
        return

    print("正在合并影像...")
    mosaic, out_trans = merge(src_files)

    out_meta = src_files[0].meta.copy()
    out_meta.update({
        "driver": "GTiff",
        "height": mosaic.shape[1],
        "width": mosaic.shape[2],
        "transform": out_trans,
        "crs": src_files[0].crs,
        "dtype": mosaic.dtype,
        "count": 1,
        "nodata": np.nan
    })

    output_merge = os.path.join(output_path, str(M), 'P6_MPDI_merged', 'MPDI_merged.tif')

    if not os.path.exists(os.path.dirname(output_merge)):
        os.mkdir(os.path.dirname(output_merge))

    with rasterio.open(output_merge, 'w', **out_meta) as dst:
        dst.write(mosaic)

    return mosaic, out_meta


if __name__ == '__main__':

    # input_path = r'D:\河北省墒情分析\hbsq0522n\test20250826\ycl16'  # 输入文件文件夹

    # shapefile_path =  r'D:\河北省墒情分析\hbsq0522n\hebei20250701\行政区划\prov_13河北_B2.shp' # 矢量裁剪MPDI文件
    # shapefile_path2 = r'D:\河北省墒情分析\hbsq0522n\hebei20250701\行政区划\地级区划'  # 重分类后裁剪的矢量文件
    # shapefile_path3 = r'D:\河北省墒情分析\hbsq0522n\hebei20250701\行政区划\县级区划\coun_13.shp'

    input_path = r'E:\shuilibu\河北墒情分析\test'  # 输入文件文件夹

    shapefile_path = r'E:\shuilibu\河北墒情分析\河北墒情自动分析\区划数据\县级区划\coun_13.shp'  # 矢量裁剪MPDI文件
    shapefile_path2 = r'E:\shuilibu\河北墒情分析\河北墒情自动分析\区划数据\地级区划'  # 重分类后裁剪的矢量文件
    shapefile_path3 = r'E:\shuilibu\河北墒情分析\河北墒情自动分析\区划数据\县级区划\coun_13.shp'

    max_thread = 0.7  # 极大值
    min_thread = 0.00001  # 极小值

    M_s = [1.03, 1.02]  # M值

    classification_rules = {
        1: (min_thread, 0.25),
        2: (0.25, 0.35),
        3: (0.35, 0.45),
        4: (0.45, 0.6),
        5: (0.6, max_thread)
    }

    field_name = 'PAC_1'  # 矢量文件中的统计字段

    if not os.path.exists(input_path):
        print(f"错误：输入文件 {input_path} 不存在")
        sys.exit(1)
    output_path = os.path.dirname(input_path)
    # if not os.path.exists(output_path):
    os.makedirs(output_path, exist_ok=True)

    print(f'\n开始计算NDVI等值：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    for tif_file in os.listdir(input_path):
        if tif_file.endswith('.tif'):
            for M in M_s:
                MPDI_Clipped_Path = cal_MPDI(os.path.join(input_path, tif_file), output_path, M, shapefile_path, max_thread,
                                         min_thread)

    print(f'\n开始进行裁剪后合并：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print('\n正在对裁剪后的数据进行合并...')
    for M in M_s:
        output_merge, out_meta = Merge_MPDI_Tif(output_path, M)

