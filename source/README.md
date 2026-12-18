# 重新构建与渲染

> 这部分记录早期制作步骤。分享包提供最终版场景和贴图，早期输入素材与中间产物未收录。重渲染成片请参阅根目录的 README。

直接打开已有的 Blender 工程不需要安装 Python 依赖。以下命令从工程根目录执行，针对 macOS 与 Blender 5.3。重建会写入同名工程和成片，保留自己对工程的修改时请在副本上运行。

## 使用现有数据重新生成工程

`profiles.json` 保存各件轮廓、顶底三角面、孔环和倒角。平面基准间距是 450，换算至 Blender 为 4.5 个单位。`animation.json` 保存拟合后的相机参数和分件高度，长度为半个周期。`surfaces.py` 与 `studio.py` 构建物理材质及灯光。`atlas.json` 记录各个可见零件在每组图中的区域，与同一套校准材质一起使用。

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --python-exit-code 1 -P source/create.py -- --save
"$BLENDER" -b '精密拼合 · 3D.blend' --python-exit-code 1 -P source/calibrated.py
"$BLENDER" -b '精密拼合 · 3D.blend' --python-exit-code 1 -P source/check.py
"$BLENDER" -b '精密拼合 · 原机位校准.blend' --python-exit-code 1 -P source/check.py
```

## 按交付的时间曲线渲染

以下脚本只渲染 148 个不同的姿态，以反向次序补足回程。输出缓存可断点续渲，修改工程后请换用新的空缓存目录。更改回程关键帧时，改用 Blender 的“渲染动画”直接渲染第 1 至 300 帧。编码使用支持 libx264 的 FFmpeg，可在 `finish.py` 命令末尾加 `--ffmpeg /path/to/ffmpeg` 指定路径。

```sh
"$BLENDER" -b '精密拼合 · 3D.blend' --python-exit-code 1 -P source/render.py -- 2560 14 .work/physical
"$BLENDER" -b '精密拼合 · 原机位校准.blend' --python-exit-code 1 -P source/render_capture.py -- .work/capture
python3 source/finish.py .work/physical '壁纸复刻 · 独立材质.mp4'
python3 source/finish.py .work/capture '壁纸复刻 · 原机位.mp4'
```

## 可选的几何和光照图重建

`profile.py` 使用 NumPy、Shapely 和 mapbox-earcut 从参数轮廓生成网格数据。`prepare.py` 调用 Clang 和 C++17 光栅化程序，使用 NumPy 和 OpenCV 读取 2560 × 1440 的原始视频，按可见性采样邻近姿态，再烘焙分件图集。只有重新生成校准贴图时才需要原片。现有数据已经齐全。几何有改动时，应在更新图集后重新生成两个工程。

```sh
python3 source/profile.py
python3 source/prepare.py "/path/to/reference.mp4"
```
