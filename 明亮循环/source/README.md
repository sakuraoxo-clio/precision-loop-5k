# 明亮循环工程源文件

> 这部分记录早期制作步骤。分享包提供最终版场景和贴图，早期输入素材与中间产物未收录。重渲染成片请参阅根目录的 README。

两份 Blender 工程可直接打开，渲染时无需原始视频或旧版工程。改动前可另存副本。以下命令在“明亮循环”目录运行。

## 直接检查和渲染

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b '明亮循环 · 原机位.blend' --python-exit-code 1 -P source/check.py
"$BLENDER" -b '明亮循环 · 3D.blend' --python-exit-code 1 -P source/check.py
"$BLENDER" -b '明亮循环 · 原机位.blend' --python-exit-code 1 -P source/render_capture.py -- renders/main
"$BLENDER" -b '明亮循环 · 3D.blend' --python-exit-code 1 -P source/render.py -- 2560 14 renders/pbr
python3 source/finish.py renders/main '明亮循环 · 原机位 60fps.mp4' --fps 60
python3 source/finish.py renders/main '明亮循环 · 原机位 30fps.mp4' --fps 30 --step 2
python3 source/finish.py renders/pbr '明亮循环 · 独立材质 30fps.mp4' --fps 30
python3 source/measure.py ./*.mp4
```

`render.py` 和 `render_capture.py` 支持断点续渲，请在修改工程后换用空的渲染目录。编码需要支持 libx264 的 FFmpeg，可在编码命令后加 `--ffmpeg /path/to/ffmpeg`。检测脚本需要 NumPy 和 OpenCV。

## 时间与机位

- `motion.json` 按 60 fps 保存 301 个不同的相机姿态和每个零件的高度。前半程为 0 到 300，回程为 299 到 1。30 fps 版采样偶数序号。Blender 从第 1 帧开始编号，片尾范围之外有一帧作为回到开头的参考。
- `motion.py` 从旧版动作得到新时间曲线。两个转向点的时间导数为零，末段相机位置经过平滑。相机固定曝光 +0.30 EV。独立材质版使用 250 mm 等效建模镜头，校准版使用 258 mm，去掉原片边缘的窄黑条。
- `retime.py` 重设相机、焦距对应的对焦距离和各件的 Z 轴曲线。`calibrated.py` 将每个姿态的表面图和深度绑定到对应的网格。若自行改变了回程运动，请从 Blender 中直接渲染整段，跳过仅计算前半程的脚本。
- 物理材质版交付成片使用 14 采样和降噪。3D 工程仍保留 48 采样，可按需提高。

## 重新计算校准贴图

这一步只在改动轮廓或时序后需要。它会读取上一级旧工程的 148 张 `校准材质/Surface_*.png`。现有 301 张校准图已生成，正常播放和渲染无需这一步。重新制作时使用工程副本，先将副本中的“校准材质”目录改名保留，再运行命令。需要 Clang、NumPy、SciPy 和 OpenCV。

```sh
mkdir -p ../.work
python3 source/motion.py source/base.json
clang++ -std=c++17 -O3 -ffast-math -dynamiclib source/light.cpp -o ../.work/light.dylib
python3 source/radiance.py plan correct
python3 source/bake.py
"$BLENDER" -b '明亮循环 · 3D.blend' --python-exit-code 1 -P source/retime.py -P source/calibrated.py -- --calibration
```

`mesh.py` 和 `light.cpp` 计算各个姿态的可见表面和深度。`radiance.py` 从旧图集按零件读取颜色，用平滑后的高光白点和中间调曲线补偿渐暗。`bake.py` 根据相邻两次采样的三维运动、可见性和双向光流估算中间姿态的反射，再将颜色及深度分件打包。校准图依赖原机位，快速遮挡和玻璃反射边缘仍可能有细微插值误差。
