# 平滑循环 · Precision Loop

56 个零件在一段 10 秒的微距镜头中起伏、拼合，再回到起点。Blender Cycles 渲染，**5120 × 2880 · 60 fps · HEVC Main 10 · 无声**。

![平滑循环的成片画面](./preview.jpg)

## 下载

| 想做什么 | 下载文件 | 内容 |
| --- | --- | --- |
| 直接看成片 | [5K 视频](https://github.com/sakuraoxo-clio/precision-loop-5k/releases/download/v1.0.0/Precision-Loop-5K-60fps.mp4) | 原始 MP4，600 帧，约 156 MiB |
| 在 Mac 上用作屏保 | [macOS 屏保](https://github.com/sakuraoxo-clio/precision-loop-5k/releases/download/v1.0.0/Precision-Loop-macOS-arm64.zip) | Apple 芯片，macOS 13 及以上，已内置 5K 视频 |
| 看模型、改材质 | [Blender 轻量包](https://github.com/sakuraoxo-clio/precision-loop-5k/releases/download/v1.0.0/Precision-Loop-Blender.zip) | 独立物理材质版和灰模版，贴图已内嵌 |
| 复现原机位或重新渲染 | [完整工程](https://github.com/sakuraoxo-clio/precision-loop-5k/releases/download/v1.0.0/Precision-Loop-Project.zip) | 三份 Blender 场景、301 张校准图、素材、源码、离线预览、5K 成片和屏保 |

[全部下载与 SHA-256 校验文件](https://github.com/sakuraoxo-clio/precision-loop-5k/releases/tag/v1.0.0) · GitHub 页面上的 **Code → Download ZIP** 包含代码、参数、基础材质和文档。需要模型、校准图或成片时，请从上表下载。

## 看动画，改模型

下载完整工程后，先完整解压。用 **Blender 5.3** 打开 `平滑循环` 文件夹中的场景。

- **平滑循环 · 原机位.blend** 用于成片。校准材质根据机位和姿态读取分件颜色与深度。请将旁边的 `校准材质` 文件夹和工程放在一起。只移动单个文件会导致贴图丢失。
- **平滑循环 · 3D.blend** 使用独立物理材质和摄影棚灯光。需要换角度、换材质时从这里开始。独立打光与原机位校准版的观感会有差异。
- **灰模预览.blend** 适合查看轮廓、倒角和零件的运动关系。
- **循环预览.html** 支持离线查看 1440p 的 60 fps、120 fps 和边缘对比。120 fps 版含计算生成的中间帧。看原尺寸请直接播放 `5K 屏保` 下的 MP4。

时间轴为 1 至 600 帧。第 601 帧作为插值参照，和起始姿态重合。往返动画只渲染 301 个独立姿态，编码顺序为 0 → 300 → 1，两个折返点各出现一次。修改为非对称动画后，请渲染完整时间轴。

## 在 Mac 上使用

解压屏保包，双击其中的 `.saver`，按 macOS 提示安装并在系统设置中选用。此版本使用本机临时签名，未经 Apple 公证。若系统阻止打开，可以审阅源码并在本机编译，或直接播放 MP4。其他平台可用支持 5K HEVC 10-bit 的播放器。

在已安装 Xcode 命令行工具和 FFmpeg 的 Apple 芯片 Mac 上，从完整工程根目录执行以下命令即可重新构建屏保，输出到新文件。

```sh
cd '平滑循环/5K 屏保'
zsh 源码/build.sh "$PWD/平滑循环 · 5K 60fps.mp4" "$PWD/PrecisionLoop-local.saver"
```

如果只下载了源码和单独的 5K 视频，请用下载的 MP4 绝对路径替换第一个参数。

## 从 Blender 重新渲染 5K

场景默认按 2560 × 1440 预览。脚本在渲染时设置原生 5120 × 2880 分辨率。成片的细节也受原校准图与运动模糊影响。部分玻璃反光和遮挡边缘可能有轻微插值误差。

需要完整工程、支持 Metal 的 Apple 芯片 Mac、Blender 5.3、Xcode 命令行工具、Python 3、NumPy、OpenCV 以及支持 VideoToolbox 的 FFmpeg。从完整工程根目录执行以下命令。中间帧会占用十几 GB 以上空间，渲染时会同时使用 CPU 和 GPU。

```sh
cd '平滑循环/5K 屏保'
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install numpy opencv-python
zsh 源码/续渲.zsh
```

默认输出到 `重新输出`。可用环境变量 `BL`、`PY`、`FF` 指定工具路径。修改模型或动画后，用 `zsh 源码/续渲.zsh "$PWD/另一次渲染"` 指定一个新目录，避免复用旧帧。

## 源码与素材

- [平滑循环的制作与检查](./平滑循环/source/README.md) · 相机与零件运动、逐件校准、编码、边缘跟踪与预览。
- [5K 渲染与屏保源码](./平滑循环/5K%20屏保/源码/) · [成片与连播测试记录](./平滑循环/5K%20屏保/使用和检查记录.md)。
- [初始建模](./source/) 和 [早期亮度调整](./明亮循环/source/) 保留了制作过程。早期输入视频和旧版本的中间图集未随包发布。重渲染最终版可直接使用完整工程随附的 301 张校准图。
- 物理材质使用 [ambientCG](https://ambientcg.com/) 的 Concrete034、Sponge001、Styrofoam004、Terrazzo005，环境光使用 [Poly Haven 的 Studio Small 09](https://polyhaven.com/a/studio_small_09)。
