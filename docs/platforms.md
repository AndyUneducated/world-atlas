# 以 Linux 构建为准（M316）

上线的网站是 CI 在 Linux 上构建的。别的系统（作者的 Mac）构建出的地图有细微差别。
2026-12-30 有三张区划名片的正文链接了只在 Mac 构建里才有的街道，CI 因此失败。这一页写明差别从哪里来、已经去掉了哪些、剩下的怎么管。

## 一、差别从哪里来

地图是生成的：地形、线路、街道一层层算出来。两台机器算同一个数，最后一位可能不同；这本身无害，直到某个决定正好取决于这一位（两条几乎等价的路径哪条更省、两个相等的距离谁排在前），两台机器就画出不同的路，再往下街道的布局和名字、车站的位置都跟着变。

M316 用逐阶段摘要（`ATLAS_TRACE`，见第五节）和逐函数对比查过，原因分三层：

| 层 | 现象 | 处理 |
|:--|:--|:--|
| 本项目代码里的三种写法 | `np.hypot`、矩阵乘法（`@`、`np.dot`、`numpy.linalg`、`np.cov`，背后是 BLAS/LAPACK）每种处理器各有一套实现，末位不同；`np.argsort` 不指定稳定排序时，相等的键谁先谁后由处理器的排序实现决定 | **已从根上改掉**，并由检查禁止（第二节） |
| C 库和编译器 | `exp`、`sin`、`cos`、`log`、`pow`、`atan2`（地形里大量使用）和 GEOS 的几何运算，在 macOS 上和 Linux 上末位不同；同一版本的 Linux 上，ARM 和 x86 相同 | 不能在本项目里改。所以上线的构建固定在 Linux 上做，Mac 对照 Linux 的记录检查（第三节） |
| CI 自身 | 带 AVX-512 的处理器上，numpy 的 `exp`、`pow`、排序等走另一套实现；GitHub 的机器有的带、有的不带 | CI 关掉这几套（`NPY_DISABLE_CPU_FEATURES`），并把系统镜像固定为 `ubuntu-24.04`，不再跟 `latest` |

实测（HEAD 06639231 的代码，各自从头构建）：

- 地形高程 `elev` 在 Mac 和 Linux 之间有 6% 的格子不同，最大相差 15 个末位（约 1.4×10⁻¹² 米）；陆地轮廓和行政区划分完全相同。
- 改之前，Mac 构建和线上（CI）构建相比：名片 65,735 张对 65,731 张，118 张只在 Mac 有、114 张只在线上有（一座城市的 117 条街道和 3 座地铁站），另有约 500 处字段不同。
- 改掉三种写法之后，同一份代码在这台 Mac 上和在 Linux 上构建：**名片同为 65,731 张，生成的名片完全相同，只有 5 张名片不同**，都是线路（西卢阿真空磁悬浮、东岸线、米纳高速铁路、加州高速铁路、环北维京岛高速）：走向在近乎等价的路径之间不同，带出桥隧长度和最长的防雪棚。
- 另有两个领地议会里得票并列的政党，Mac 和 Linux 排出的次序不同：选举模型里比较得票前没有取整，已改（`politics.level`），现在都按源文件的次序。
- 改之前，Linux 上 ARM 和 x86 的构建也不同（拉诺瓦的 117 条街道正是这一类）；改之后两者逐字节相同（第四节的表）。

剩下的 5 张来自第二层：线路寻路在海面和坡度封顶的地段有大量恰好等价的走法，谁胜出取决于上游高程末位的舍入。
要彻底去掉，得把寻路的代价改成整数（等价就是严格相等，由格子编号定先后）；那会让线上已有线路的走向在这些等价地段重画一遍，属于改地图，M316 没有做，留给用户定。

## 二、已经改掉的，和禁止再写的

- `pipeline/atlas/grid.py` 的 `hypot(a, b)`（`sqrt(a*a + b*b)`）和 `dot(a, b)`（逐项相乘再相加）：只用乘、加、开方，这三样 IEEE 754 规定了唯一的舍入结果，所以每台机器得到的每一位都相同。地图阶段的 22 处 `np.hypot`、4 处矩阵乘法、1 处协方差特征值（改成闭式）都换成了它们。
- 所有 `np.argsort` 都写 `kind="stable"`（相等的键保持原来的先后）。
- **检查**：`pipeline/atlas/numerics.py`（`build.py --check`）。地图阶段能运行到的任何模块里再出现上面这些写法，`--check` 不通过，指出文件和行，并说该写什么。它读的是语法树而不是字面：numpy 换了名字导入、方法调用（`a.dot(b)`）、不带空格的 `@`、`argsort` 写成方法，都认；`from numpy import …`、`scipy.linalg`、`__import__`、`importlib` 这些会把调用藏起来的导入写法本身就被拒绝。「地图阶段能运行到的模块」由同一个函数从语法树取（`cache.imports`），函数里的延迟导入也算。
- **它查不到的**：别的库内部自己走到这些运算（比如 scipy 某个函数里面用了 BLAS）。这要靠第三节的记录兜住：构建出的地图和记录不同，CI 就停下。

## 三、Linux 构建的记录

`world/registry/linux-build.json`（入库）记下 Linux 构建里取决于平台的事实：

- `made`：谁构建的、由什么构建的。机器的各项（系统、处理器、C 库、Python、numpy、scipy、shapely、GEOS、Pillow：`cache.machine`，也是每个缓存键的一部分）；所在的提交；`inputs`，「这张地图是由什么做的」的键（`mapstage.inputs_key`：地图阶段的代码、`schema/`、每个地区的输入、合并之后各步读的源数据，不含机器）。只接受 Linux 的。
- `generated`：地图阶段生成、而源文件里没有记录的每张名片（街道、支路、地铁线和地铁站、识别出的地貌……）的编号和中文名。
- `figures`：参加纪录评比的每张名片被评比的数字（线路长度、最长的桥、隧道、防雪棚、岛屿面积、山峰高度、车速……，见 `atlas/figures.py` 的 `RECORDS`）。

每次构建（任何机器）在地图阶段开始时删掉上一次的 `.cache/map/build-record.json`，地图阶段结束时写出这一次的。所以这个文件要么是这一次构建的，要么不存在；即使后面的检查让构建停下，它也已经在了。

本地的检查对照入库的记录（`atlas/linux.py`，登记在 `atlas/checks.py`）：

- **源文件只能提到 Linux 构建里有的生成名片**：正文里的 `[[编号]]` 或字段里的编号，如果指向一张生成的名片，这张名片必须在记录的 `generated` 里。只在本机构建里才有的街道不能链接，`--lint`、`--text`、完整构建都会停下并指出是哪张名片的哪个编号。
- **纪录只按 Linux 的数字评**：名片声明的纪录（`records:`、`{{record:…}}`）是否成立，用记录里的数字判断，所以 Mac 上和 CI 上的结论相同。参加评比的名片在记录里没有数字（地图改过而记录还没更新），就是错误，并说明该跑什么；不拿本机的数字顶替，一条纪录不会按两台机器的数字混着评。
- 记录不存在、或不是 Linux 构建的，`--check` 不通过。

正文里用记号写的数字（`{{stats.length_km}}` 等）由各自的构建填自己的数，所以 Mac 上那几张名片显示的数字和 Linux 构建不同；上线的是 Linux 的。

**CI**（`.github/workflows/deploy.yml`）：每次运行都把这次构建的 `.cache/map/build-record.json` 作为产物 `linux-build` 上传（构建失败也传；重跑同一次运行会覆盖）；随后 `python pipeline/tools/machines.py check` 比较它和入库的记录，不一致就失败，并写明怎么更新。这一步不管构建那一步成败都会跑：构建是按入库的记录评名片的，记录过期时它可能停在一条其实没错的链接或纪录上，由这一步说明真正的原因是记录过期。

**更新记录只有一个工具**，`pipeline/tools/machines.py`：

```sh
python pipeline/tools/machines.py pull           # 取回本分支最近的、由这棵树的地图做出的 CI 记录，写进 world/registry/linux-build.json（需要已登录的 gh）
python pipeline/tools/machines.py pull <运行号>
python pipeline/tools/machines.py adopt <文件>   # 采用一份记录文件（npm run data:linux 会自动做这一步）
python pipeline/tools/machines.py diff           # 本机上一次构建和记录的差别：哪些生成名片、哪些数字不同
python pipeline/tools/machines.py check          # CI 用：入库的记录就是这次构建的吗
```

`pull` 和 `adopt` 只收「这棵树的地图」的记录：记录的 `inputs` 要和本地算出的相同（提交只是告知，不作比较：只改了正文时提交变了而地图没变，记录仍然有效）。还在跑的运行、在地图建好之前就失败的运行没有记录；别的提交的运行给的是别的地图的记录，会被跳过并说明原因。

改了地图（地形、线路、街道、生成参数）以后的流程：`npm run data:linux`（见下）在本机做一次 Linux 构建并自动更新记录；`python pipeline/build.py --lint` 列出因此失效的链接；改好后连同记录一起提交。
如果没有先在本机做 Linux 构建就推送，CI 会在「Check the record of the Linux build」一步失败，照提示 `pull` 再提交即可，网站不会带着错的数据上线；这次运行建好的地区已经存进 CI 的缓存，下一次运行不用重建。

## 四、「Linux 构建」的定义，和在本机做它

只有一个定义，CI 和本机容器是同一个：

| | 定义 | CI | 本机容器 |
|:--|:--|:--|:--|
| 系统和 C 库 | Ubuntu 24.04（glibc 2.39） | `runs-on: ubuntu-24.04` | `FROM ubuntu:24.04`（`scripts/linux.Dockerfile`） |
| Python | `pipeline/python-version` 里写的版本，`actions/python-versions` 为 ubuntu-24.04 编译的那一份 | `setup-python` 读这个文件 | Dockerfile 按这个文件从同一处下载同一份 |
| 数值库和 GEOS | `pipeline/requirements.txt` 钉死的 numpy、scipy、shapely（GEOS 随 shapely 的包） | `pip install -r` | 同 |
| Pillow（画陆地轮廓的栅格、编码地形瓦片） | `requirements.txt` 的 `pillow==13.0.0`，钉死（M334；此前是 `>=11`，CI 每次取当时最新的） | `pip install -r` 每次运行取当时最新的 | 镜像里 `pip install` 那一层建成时取到的版本，`requirements.txt` 不变就一直是它 |
| numpy 的处理器专用实现 | 关掉 AVX-512 那几套 | 工作流的 `NPY_DISABLE_CPU_FEATURES` | `scripts/linux.sh` 设同一个值 |

换其中任何一样都是有意为之：改 `pipeline/python-version` 或工作流里的镜像，然后重做记录。这些版本都在每个地区和地图的缓存键里，也在记录的 `made` 里，所以换了以后旧的缓存不会混进来。Pillow 是例外：它没有钉死，CI 和容器可以是两个版本，新版本一发布 CI 就自己换上；M334 起它的版本在键和 `made` 里（`cache.machine`），所以换了以后各地区重建一次、不会混用，但换的时机不由我们定。钉死它（连同只写 `terrain.pmtiles` 的 `pmtiles`）要先确认 CI 和容器现在各装的是哪个版本。

```sh
npm run data:linux             # scripts/linux.sh：建好容器镜像，容器里完整构建，并把这次构建的记录写进 world/registry/linux-build.json
VERIFY=1 npm run data:linux    # 再在容器里跑 verify.py（要读 1 GB 的建筑图层，Docker 至少要 16 GB 内存；8 GB 时被系统杀掉）
sh scripts/linux.sh --text     # 容器里跑 build.py 的其他命令
```

容器的 `.cache` 是 Docker 卷 `atlas-linux-cache`，不用本机的 `.cache`（键里有系统，两边的结果不会被认错，但各自构建完会清掉对方同名地区的旧结果）。
做完以后 `public/data` 是 Linux 的构建（构建本身已经跑过名片的全部检查）。在本机可以照常对它跑 `npm run test:site`、`python pipeline/tiles.py` 和 `verify.py`；`verify.py` 里查地图的两项（「地图是今天的」「再跑一遍字节相同」）在本机会不通过，这是对的：本机自己的地图是另一份。

默认的 `linux/arm64` 容器按本机速度跑。同时构建几个地区由容器的内存决定（M327，`scripts/linux.sh`）：每 5 GB 一个、最多 4 个，所以 Docker Desktop 默认的 8 GB 仍是一次一个（放不下两个大地区），调到 16 GB（Settings → Resources → Memory）是一次三个；运行时第一行写明用了几个，`JOBS=n` 可以直接指定。同时建几个不改变结果：每个地区只由自己的输入决定（CI 一次建 4 个，记录以它为准）。要和 CI 用同一种处理器，设 `ATLAS_LINUX_PLATFORM=linux/amd64`（在 ARM 上是模拟执行）。

实测（2026-12-30，M316 交付时的代码，各自从头构建）：

| 比较 | 结果 |
|:--|:--|
| 上面定义的容器（Ubuntu 24.04、glibc 2.39、CI 的那份 Python 3.14.11），`linux/arm64` | 入库的记录取自这一次构建。八个地区加合并、名片共约 15 分钟 |
| 它 对 另一个系统的容器（Debian、glibc 2.41、另一份编译的 Python 3.14.11），同为 `linux/arm64` | `entities.json` 逐字节相同：这两个 C 库版本、两份 Python 编译，在这张地图上没有差别 |
| 那个 Debian 容器的 `linux/arm64` 对 `linux/amd64`（模拟执行） | **所有输出文件逐字节相同**：`entities.json`、19 个图层（含 1 GB 的建筑）、路网、地形瓦片、警告。模拟的 x86 全程约 35 分钟 |
| 同样的比较，改掉三种写法之前（HEAD 06639231；arm64 容器对线上的 x86 构建） | 拉诺瓦一个地区就有 117 张生成名片不同 |
| 容器 对 线上（CI 用改之前的代码构建） | 名片同为 65,731 张，生成的名片完全相同；12 张不同：3 张是有意的改动（一条地铁线多了 `records`，两个领地议会里得票并列的政党次序），9 张是数字（3 条线路的走向、5 个行政区的图上面积、1 个外接框） |
| 这台 Mac（macOS，ARM）对 容器，同一份代码 | 名片同为 65,731 张，生成的名片完全相同；5 张不同，都是线路的走向（第一节） |

**证明了什么，没证明什么：**

- 证明了：同一份代码，Linux 上 ARM 和 x86 的构建逐字节相同；glibc 2.39 和 2.41 之间、两份不同编译的 Python 之间也相同。本机容器按定义和 CI 是同一个系统、同一份 Python、同样的库。
- x86 那一次是在 ARM 上**模拟执行**的（Docker Desktop）。模拟器向 numpy 报告的处理器能力到 `X86_V3`（AVX2、FMA）为止，numpy 实际走的就是这一档的实现，和关掉 AVX-512 以后的 CI 机器同档；但「模拟出来的 AVX2 和真处理器的 AVX2 每一位都相同」这一点没有在真机器上验证过。
- 没证明：在 GitHub 的真机器上，CI 构建出的地图和入库的记录相同。带 AVX-512 的机器靠 `NPY_DISABLE_CPU_FEATURES` 退回同一档实现，这个开关在模拟的 x86 上验证过会被 numpy 接受，在真的 AVX-512 机器上没有跑过。
- 上表「容器对线上」的 9 张数字差别，是三种写法改掉本身带来的（线上是改之前的代码），还是上面没证明的那一点带来的，要等 CI 跑过才知道。
- `numerics` 查不到别的库内部的处理器相关运算（第二节）；地图阶段的记录外壳看得到读了哪张表、看不到读了表里哪几条记录（地区的键里放哪些名片记录仍由 `World.region_sources` 按内容挑）。
- 无论如何，最后的裁判是 CI 的 `check`：构建出的和入库的记录不同就失败并给出更新办法，不会悄悄上线。

## 五、查差别的工具

```sh
ATLAS_TRACE=<目录> python pipeline/build.py --fresh     # 每个地区一份 <地区>.json：每个阶段之后各项结果的摘要
python pipeline/tools/machines.py trace <目录甲> <目录乙>   # 两台机器各跑一遍后比较
```

每项结果有两个摘要：精确的（逐字节）和粗略的（浮点数按单精度、坐标按约一米）。两台末位不同的机器，精确摘要几乎立刻就不同，这不说明什么；粗略摘要第一次不同的那个阶段，就是「末位的差别变成了不同的决定」的地方，是本项目代码该改的地方。

## 六、对新增内容的三样保证

1. **检查**：`numerics.errors`（`--check`：地图代码不许用处理器相关的运算）、`linux.form_errors`（`--check`：记录在、是 Linux 的）、`linux.reference_errors`（`--lint`、构建、`verify.py`：源文件只提到 Linux 构建里有的生成名片）、纪录只按记录的数字评（`figures.Standing`，缺数字报错）、地图阶段读了键里没有的表或文件就停下（`mapstage.held`）、CI 的 `machines.py check`（记录过期就失败）、`machines.py adopt` 不收别的地图的记录。
2. **入口**：`npm run data:linux` 自动更新记录；`machines.py pull` 从 CI 取回；`pipeline/new_region.py` 新建地区后的第一次构建照此流程。
3. **规则**：本页；`docs/adding-a-region.md` 的构建步骤指向本页。

以前的做法都已删除：`DECISIONS.md` M141/M142「名片上的数字以 Linux 构建为准」靠手抄，M314 给三张名片手钉的 Linux 最长结构，以及只在 Mac 上失败的两项检查。
