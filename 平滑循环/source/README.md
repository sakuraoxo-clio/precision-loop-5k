# 平滑循环工程源文件

两个 Blender 5.3 工程可以单独打开。原机位工程从同目录下的“校准材质”读取分件的颜色和深度。独立材质工程内嵌了纹理和环境光。下列命令在本版“平滑循环”目录下运行。修改工程后请使用新的空渲染目录，以免沿用旧帧。

## 原机位成片

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b '平滑循环 · 原机位.blend' --python-exit-code 1 -P source/check.py
"$BLENDER" -b '平滑循环 · 3D.blend' --python-exit-code 1 -P source/check.py
"$BLENDER" -b '平滑循环 · 原机位.blend' --python-exit-code 1 -P source/render_capture.py -- renders/main
python3 source/finish.py renders/main '原机位 60fps.mp4' --fps 60
```

编码使用 Python、NumPy、OpenCV 和支持 libx264 的 FFmpeg。需要指定 FFmpeg 时可加 `--ffmpeg /path/to/ffmpeg`。编码前会替换与邻域灰度差异过大的孤立像素。加 `--raw` 可保留原始像素。

两个工程都按 60 fps 设置。时间轴从第 1 帧到第 600 帧，第 601 帧与起始姿态相同，留作插值参照。往返路径对称，渲染脚本只计算前 301 帧，编码时按索引 0 到 300，再从 299 到 1 播放。若改成非对称运动，请直接在 Blender 中渲染整段。修改机位、灯光和材质请用 3D 工程。可通过下面的命令渲染独立材质版。

```sh
"$BLENDER" -b '平滑循环 · 3D.blend' --python-exit-code 1 -P source/render.py -- 2560 48 renders/pbr
python3 source/finish.py renders/pbr '独立材质 60fps.mp4' --fps 60 --raw
```

## 生成高刷版并检查

120 fps 版使用 60 fps 原机位渲染结果。每两个相邻姿态之间，按三次样条计算相机与零件高度，投影深度后用双向光流校正反光和遮挡。该步骤使用随附的相机和网格数据，改动后需同步更新这些数据。需要 macOS、Clang、SciPy、NumPy、OpenCV。

```sh
mkdir -p ../.work
clang++ -std=c++17 -O3 -ffast-math -dynamiclib source/light.cpp -o ../.work/light.dylib
clang++ -std=c++17 -O3 -ffast-math -dynamiclib source/half.cpp -o ../.work/half.dylib
python3 source/highrate.py renders/main renders/high
python3 source/finish.py renders/high '原机位 120fps.mp4' --fps 120
python3 source/measure.py '原机位 60fps.mp4' '原机位 120fps.mp4'
python3 source/pts.py '原机位 60fps.mp4' '原机位 120fps.mp4'
python3 source/track.py '原机位 60fps.mp4' renders/tracked
```

`pts.py` 读取环境变量 FF 或系统路径中的 ffmpeg。跟踪时使用前五秒及转向后的第一帧。每帧在半分辨率取最多 2500 个角点，计算它们相对于前后帧的位置，并反向跟踪剔除不可靠点。所有位移折算回 2560 × 1440 像素。画面四侧各 15% 宽或高的区域合为外圈。在跟踪数组中，第 15 列记录外圈点中相邻两段位移向量之差大于 1 像素的占比。全段取各帧占比的均值。这个指标也包含真实加减速和反光变化，适合同帧率对比。

## 重建材质图集

成片播放和重新渲染都可直接使用随附的 301 张图。仅在重新构造光照图集时，才需读取上级“明亮循环”工程原有的 301 张校准图。下列操作会写入工程，请在副本上运行。先执行上面的编译命令。

```sh
python3 source/motion.py
PYTHONPATH=source python3 -c 'from mesh import create_plan; create_plan()'
python3 source/scan.py
python3 source/solve.py
python3 source/bake.py
"$BLENDER" -b '../明亮循环/明亮循环 · 3D.blend' --python-exit-code 1 -P source/retime.py
"$BLENDER" -b '平滑循环 · 3D.blend' --python-exit-code 1 -P source/retime.py -P source/calibrated.py -- --calibration
sh source/compare.sh '../明亮循环/明亮循环 · 原机位 60fps.mp4' '原机位 60fps.mp4' '边缘对比 60fps.mp4'
```

`motion.py` 按各个联动组平滑升降曲线，中心玻璃的调整幅度较小。相机曝光固定为 +0.30 EV，校准机位使用 258 mm 镜头以裁去窄黑边。材质数据按物件可见区域展开，沿双向轨迹检查前后各 9 帧。银色底座下降时额外跟踪长槽的几何特征。快速移动的外圈零件按速度和方向积分快门，低速部位保留清晰度。再按新姿态、深度和物件编号重建图集。对比视频的生成脚本使用 macOS 自带字体和支持 drawtext 的 FFmpeg。

## 连续预览

预览页通过浏览器 Media Source Extensions 将同一段视频顺序接入播放缓冲区。每次只保留当前和下一段所需的数据，按本地文件方式打开时不需要网络服务。浏览器若不支持此方式，会回退到同目录 MP4 的原生循环。

`连续预览` 中的三个脚本仅封装离线播放所需的视频数据。替换成片后，在“平滑循环”目录执行 `python3 source/preview.py` 同步生成预览数据。该步骤用 FFmpeg 重新封装现有 H.264 流，不再压缩像素。保留原文件名和 10 秒时长。
