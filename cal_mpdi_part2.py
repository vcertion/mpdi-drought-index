import rasterio
import numpy as np
import geopandas as gpd
import pandas as pd
import os



if __name__ == '__main__':
    input_path = r'E:\shuilibu\河北墒情分析' #不同M值文件夹所在的目录
    shp_path = r'E:\shuilibu\河北墒情分析\New_Shapefile.shp'  # 修改为点shp路径
    output_csv = os.path.join(input_path, 'points_tif_values.csv') #输出的统计文件
    id_field = r'Id'#用于统计分类的点字段

    # 读取点数据一次
    points_gdf = gpd.read_file(shp_path)

    results = []

    # 遍历input_path下的子文件夹（M值）
    for item in os.listdir(input_path):
        item_path = os.path.join(input_path, item)
        if not os.path.isdir(item_path):
            continue

        # 尝试将文件夹名解析为M值；若失败则跳过
        try:
            M = float(item)
        except Exception:
            continue

        # 在子文件夹中寻找包含'P6'的目录
        for item2 in os.listdir(item_path):
            if 'P6' not in item2:
                continue
            item_path2 = os.path.join(item_path, item2)
            if not os.path.isdir(item_path2):
                continue

            # 遍历tif
            for tif_file in os.listdir(item_path2):
                if not tif_file.endswith('.tif'):
                    continue
                tif_path = os.path.join(item_path2, tif_file)

                try:
                    with rasterio.open(tif_path) as src:
                        # 为当前栅格准备同一坐标系的点数据副本
                        if points_gdf.crs != src.crs:
                            pts = points_gdf.to_crs(src.crs)
                        else:
                            pts = points_gdf

                        band1 = src.read(1)  # 单波段，如多波段按需调整

                        # 提取每个点的值
                        for idx, row in pts.iterrows():
                            x, y = row.geometry.x, row.geometry.y
                            r, c = src.index(x, y)

                            if 0 <= r < src.height and 0 <= c < src.width:
                                val = band1[r, c]
                                # 若有nodata，转为NaN
                                if src.nodata is not None and val == src.nodata:
                                    val = np.nan
                            else:
                                val = np.nan

                            pid = row[id_field] if id_field is not None else idx
                            results.append({
                                'point_id': pid,
                                'M': M,
                                'tif_name': tif_file,
                                'tif_value': val
                            })

                    print(f'完成: M={M}, {tif_file}')

                except Exception as e:
                    print(f'处理失败: M={M}, {tif_file}, 错误: {e}')

    # 汇总为CSV
    if len(results) == 0:
        print('未提取到任何值。')
    else:
        df = pd.DataFrame(results)
        # 可选：按需要透视为每个点每个M一列
        pivot_df = df.pivot_table(index=['point_id'], columns=['M'], values='tif_value', aggfunc='mean')
        pivot_df = pivot_df.reset_index()
        pivot_df.to_csv(output_csv, index=False, encoding='utf-8-sig')
        print(f'已保存CSV: {output_csv}')