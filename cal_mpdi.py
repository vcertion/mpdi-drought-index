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
import multiprocessing
from concurrent.futures import ProcessPoolExecutor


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


def reclassify_mpdi(mpdi, out_meta, output_path, classification_rules):
    reclassify_path = os.path.join(output_path, 'P7_MPDI_reclassify')
    os.makedirs(reclassify_path, exist_ok=True)

    output_reclassify_path = reclassify_path + '\\' + 'reclassify_mpdi.tif'

    reclassified = np.zeros_like(mpdi, dtype=np.float32)
    # mpdi = np.where(mpdi == -9999, np.nan, mpdi)

    for new_value, (min_val, max_val) in classification_rules.items():
        if max_val == np.inf:
            mask = (mpdi >= min_val)
        else:
            mask = (mpdi >= min_val) & (mpdi < max_val)
        reclassified[mask] = new_value
    out_meta.update({
        "nodata": np.nan,
    })
    with rasterio.open(output_reclassify_path, 'w', **out_meta) as dst:
        dst.write(reclassified)

    return reclassified


def analyze_by_shapefile_features(idx, row, mpdi_reclassified, mpdi_profile, mpdi_2d, field_name, features_stats):
    try:
        # gdf = gpd.read_file(shapefile_path)
        # # mpdi_data = np.where(mpdi_data==-9999,np.nan,mpdi_data)
        # if gdf.crs != mpdi_profile['crs']:
        #     print(f"转换SHP坐标系统从 {gdf.crs} 到 {mpdi_profile['crs']}")
        #     gdf = gdf.to_crs(mpdi_profile['crs'])
        #
        # features_stats = {}
        #
        # print(f"\n正在分析SHP文件中 {len(gdf)} 个要素的统计信息...")
        #
        # if field_name not in gdf.columns:
        #     print(f"字段'{field_name}'不在矢量文件中")
        #     print(f"可用字段：{list(gdf.columns)}")
        #     field_name = None
        #
        # if mpdi_data.ndim == 3:
        #     mpdi_2d = mpdi_data[0]
        # else:
        #     mpdi_2d = mpdi_data
        # for idx, row in gdf.iterrows():

        feature_id = idx
        if field_name and pd.notna(row[field_name]):
                feature_name = str(row[field_name])
        else:
                feature_name = f'Feature_{feature_id}'
        print(f"\n正在分析{feature_name}")
        geom = row.geometry

        try:
            temp_profile = mpdi_profile.copy()
            temp_profile.update({
                    'dtype': mpdi_2d.dtype,
                    'count': 1,
                    'height': mpdi_2d.shape[0],
                    'width': mpdi_2d.shape[1]
                })

                # 创建一个临时的rasterio数据集用于裁剪
            with rasterio.io.MemoryFile() as memfile:
                with memfile.open(**temp_profile) as temp_dataset:
                        # 确保数据是3D格式 (1, height, width)
                    mpdi_3d = np.expand_dims(mpdi_2d, axis=0)
                    temp_dataset.write(mpdi_3d)

                        # 裁剪栅格数据
                    feature_data, feature_transform = mask(
                            temp_dataset,
                            [geom],
                            crop=True,
                            nodata=temp_profile['nodata']
                        )
            feature_data_1d = feature_data.astype('float64').flatten()

            valid_mask = np.isfinite(feature_data_1d)
            nodata_val = mpdi_profile.get('nodata', None)
            if nodata_val is not None and not (isinstance(nodata_val, float) and np.isnan(nodata_val)):
                    valid_mask &= (feature_data_1d != nodata_val)

            valid_data = feature_data_1d[valid_mask]

            if mpdi_reclassified.ndim == 3:
                mpdi_reclass_2d = mpdi_reclassified[0]
            else:
                mpdi_reclass_2d = mpdi_reclassified

            temp_profile_cls = mpdi_profile.copy()
            temp_profile_cls.update({
                    'dtype': rasterio.float32,
                    'count': 1,
                    'height': mpdi_reclass_2d.shape[0],
                    'width': mpdi_reclass_2d.shape[1],
                    'nodata': np.nan
            })

            with rasterio.io.MemoryFile() as memfile_cls:
                with memfile_cls.open(**temp_profile_cls) as ds_cls:
                    reclass_3d = np.expand_dims(mpdi_reclass_2d.astype(np.float32), axis=0)
                    ds_cls.write(reclass_3d)

                    feature_cls = mask(
                            ds_cls,
                            [geom],
                            crop=True,
                            nodata=temp_profile_cls['nodata'],
                            filled=False  # 关键：多边形外为masked，不与“0类”混淆
                    )[0]

            feature_cls_2d = feature_cls[0]
            valid_cls = feature_cls_2d.compressed().astype(np.int64)


            total_cls = int(valid_cls.size)
            counts = np.bincount(valid_cls, minlength=6) if total_cls > 0 else np.zeros(6, dtype=np.int64)
            props = (counts / total_cls) if total_cls > 0 else np.zeros(6, dtype=np.float64)

            class_props = {
                    '背景': float(props[0]),
                    '适宜': float(props[1]),
                    '轻度干燥': float(props[2]),
                    '中度干旱': float(props[3]),
                    '重度干旱': float(props[4]),
                    '特大干旱': float(props[5]),
            }

            if len(valid_data) > 0:
                feature_stats = {
                        'count': len(valid_data),
                        'min': float(np.min(valid_data)),
                        'max': float(np.max(valid_data)),
                        'mean': float(np.mean(valid_data)),
                        'median': float(np.median(valid_data)),
                        'std': float(np.std(valid_data)),
                        'q25': float(np.percentile(valid_data, 25)),
                        'q50': float(np.percentile(valid_data, 50)),
                        'q75': float(np.percentile(valid_data, 75)),
                }
                feature_stats.update(class_props)

                features_stats[feature_name] = feature_stats
            else:
                features_stats[feature_name] = {
                        'count': 0,
                        'min': None,
                        'max': None,
                        'mean': None,
                        'median': None,
                        'std': None,
                        'q25': None,
                        'q50': None,
                        'q75': None,
                        **class_props
                }
                print(f"要素 {feature_name}: 无有效数据")
        except Exception as e:
            print(f"处理要素 {feature_name} 时出错: {e}")
            features_stats[feature_name] = {
                    'count': 0,
                    'min': None,
                    'max': None,
                    'mean': None,
                    'median': None,
                    'std': None,
                    'q25': None,
                    'q50': None,
                    'q75': None,

                }
        return features_stats

    except Exception as e:
        print(f"分析SHP要素时出现错误: {e}")
        return {}


def cal_MPDI(input_tif, output_path, M, shpfile_path, max_thread, min_thread):
    baseName = os.path.basename(input_tif).split('.t')[0]

    output_tif = os.path.join(output_path, 'P3_MPDI', baseName + '_mpdi.tif')
    output_ndvi = os.path.join(output_path, 'P1_NDVI', baseName + '_ndvi.tif')
    output_fv = os.path.join(output_path, 'P2_FV', baseName + '_fv.tif')
    output_clipped = os.path.join(output_path, 'P4_MPDI_clipped', baseName + '_mpdi_clipped.tif')
    output_clipped_outlier_handling = os.path.join(output_path, 'P5_MPDI_clipped_Outlier_handling',
                                                   baseName + '_mpdi_clipped_Outlier_handling.tif')

    if not os.path.exists(os.path.dirname(output_tif)):
        os.mkdir(os.path.dirname(output_tif))
    if not os.path.exists(os.path.dirname(output_ndvi)):
        os.mkdir(os.path.dirname(output_ndvi))
    if not os.path.exists(os.path.dirname(output_fv)):
        os.mkdir(os.path.dirname(output_fv))
    if not os.path.exists(os.path.dirname(output_clipped_outlier_handling)):
        os.mkdir(os.path.dirname(output_clipped_outlier_handling))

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

            print(f"\n正在使用SHP文件进行裁剪: {shpfile_path}")

            mpdi_clipped, profile_clipped = clip_with_shapefile(
                mpdi.astype(np.float32).reshape(1, mpdi.shape[0], mpdi.shape[1]),
                profile,
                shpfile_path,
            )
            mpdi_clipped_2d = mpdi_clipped[0]
            with rasterio.open(output_clipped, 'w', **profile_clipped) as dst:
                dst.write(mpdi_clipped_2d, 1)

            print(f"\n在对裁剪后的数据进行异常值处理...")
            # 处理无效值
            mpdi_clipped_2d = np.where(mpdi_clipped_2d <= min_thread, np.nan, mpdi_clipped_2d)
            mpdi_clipped_2d = np.where(mpdi_clipped_2d >= max_thread, np.nan, mpdi_clipped_2d)

            with rasterio.open(output_clipped_outlier_handling, 'w', **profile_clipped) as dst:
                dst.write(mpdi_clipped_2d, 1)
        else:
            print("未提供SHP文件，跳过裁剪步骤")
            mpdi_clipped_2d = mpdi
            profile_clipped = profile

        return os.path.dirname(output_clipped)


def Merge_MPDI_Tif(output_path):
    tif_files = []
    MPDI_Clipped_Path = os.path.join(output_path, 'P5_MPDI_clipped_Outlier_handling')
    for tif_file in os.listdir(MPDI_Clipped_Path):
        if tif_file.endswith('_clipped_Outlier_handling.tif'):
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

    output_merge = os.path.join(output_path, 'P6_MPDI_merged', 'MPDI_merged.tif')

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

    M = 1.03  # M值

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

    pool = ProcessPoolExecutor(max_workers=multiprocessing.cpu_count()- 2)

    print(f'\n开始计算NDVI等值：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    for tif_file in os.listdir(input_path):
        if tif_file.endswith('.tif'):
            # pool.submit(cal_MPDI,os.path.join(input_path, tif_file), output_path, M, shapefile_path, max_thread,
            #                              min_thread)
            MPDI_Clipped_Path = cal_MPDI(os.path.join(input_path, tif_file), output_path, M, shapefile_path, max_thread,
                                         min_thread)
    # pool.shutdown(wait=True)

    print(f'\n开始进行裁剪后合并：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print('\n正在对裁剪后的数据进行合并...')

    output_merge, out_meta = Merge_MPDI_Tif(output_path)

    print(f'\n开始进行重分类：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print(f"\n正在对数据进行重分类...")
    mpdi_reclassified = reclassify_mpdi(output_merge, out_meta, output_path, classification_rules)

    print(f'\n开始进行字段统计：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print('\n正在根据矢量字段统计分析...')

    gdf = gpd.read_file(shapefile_path)
    # mpdi_data = np.where(mpdi_data==-9999,np.nan,mpdi_data)
    if gdf.crs != out_meta['crs']:
        print(f"转换SHP坐标系统从 {gdf.crs} 到 {out_meta['crs']}")
        gdf = gdf.to_crs(out_meta['crs'])

    features_stats = {}

    print(f"\n正在分析SHP文件中 {len(gdf)} 个要素的统计信息...")

    if field_name not in gdf.columns:
        print(f"字段'{field_name}'不在矢量文件中")
        print(f"可用字段：{list(gdf.columns)}")
        field_name = None

    if output_merge.ndim == 3:
        mpdi_2d = output_merge[0]
    else:
        mpdi_2d = output_merge

    for idx, row in gdf.iterrows():
        # pool.submit(analyze_by_shapefile_features,idx,row,mpdi_reclassified,out_meta,mpdi_2d,field_name,features_stats)
        analyze_by_shapefile_features(idx, row, mpdi_reclassified, out_meta, mpdi_2d,
                                                   field_name,features_stats)
    # pool.shutdown(wait=True)

    if features_stats:
        output_features_stats = os.path.join(output_path, 'MPDI_features_stats.csv')
        feature_df = pd.DataFrame.from_dict(features_stats, orient='index')
        feature_df.to_csv(output_features_stats, encoding='utf-8-sig')
    else:
        print('未找到矢量文件，跳过统计分析')

    print(f'\n开始处理重分类后数据：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print('\n正在裁剪重分类后数据...')
    clipped_mpdi_reclass_path = os.path.join(output_path, 'P8_MPDI_reclass_clipped')

    os.makedirs(clipped_mpdi_reclass_path, exist_ok=True)

    reclass_3d = mpdi_reclassified if mpdi_reclassified.ndim == 3 else mpdi_reclassified[np.newaxis, ...]

    profile_for_reclass = out_meta.copy()

    profile_for_reclass.update(count=1, dtype=rasterio.float32,
                               height=reclass_3d.shape[1], width=reclass_3d.shape[2],
                               nodata=np.nan)

    for file in os.listdir(shapefile_path2):
        if file.endswith('.shp'):
            name = file.split('.shp')[0]
            file_path = os.path.join(shapefile_path2, file)
            try:
                mpdi_reclass_clipped, profile_clipped = clip_with_shapefile(
                    reclass_3d,
                    profile_for_reclass,
                    file_path
                )
            except ValueError as ve:
                continue
            # 用裁剪后的 profile 写出，避免移位
            profile_clipped_out = profile_clipped.copy()
            profile_clipped_out.update(count=1, dtype=rasterio.float32, nodata=np.nan)
            out_path = os.path.join(clipped_mpdi_reclass_path, f'{name}_MPDI_reclass_clipped.tif')
            with rasterio.open(out_path, 'w', **profile_clipped_out) as dst:
                dst.write(mpdi_reclass_clipped.astype(np.float32))

