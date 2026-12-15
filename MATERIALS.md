# 知树阅读的装帧素材

## 实物材质

[Book Pattern](https://polyhaven.com/a/book_pattern) 由 Rob Tuytel 制作。Poly Haven 将[资源许可](https://polyhaven.com/license)列为 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。下列文件为[官方文件清单](https://api.polyhaven.com/files/book_pattern)中的 1K JPG 原件，保留其原始字节。程序在本机生成装帧和中文排印。未引入外部程序代码。

| 文件 | 用途 | 发布方 MD5 |
| --- | --- | --- |
| book_pattern_col1.jpg | 棉布颜色与织纹 | 4f9551b538201ee44ba2f4d5c9492110 |
| book_pattern_nor_gl.jpg | 布纹法线 | 4a7ebf8047690aa26fbd3f451a82fd81 |
| book_pattern_Rough.jpg | 表面粗糙度 | e73a3decc3fc793db0dbe9671fa434f3 |
| book_pattern_page.jpg | 书口的纸层 | c64eef38d6aa652f69fa764679264680 |

## 环境光

Studio.exr 为 Sergej Majboroda 拍摄的 [Brown Photostudio 02](https://polyhaven.com/a/brown_photostudio_02) 的 1K OpenEXR 原件，同为 CC0。发布方 MD5 为 fb8ceb57f57abfb12175e6a1c326ac53。仅在运行时提供环境反射与间接光，未用于显示天空或背景。

## 封面

EditionPlates.png 是为本工程生成的四幅原创摄影风图版。它们是生成图，未使用电影剧照或现成书封。按左上、右上、左下、右下分别印在《雾港来信》《长河落日》《夜行手记》《纸上山河》封面。书库、陈列、取还和地标使用实体几何。这些图版不充当场景背景。

## 参考资料

- [美国国会图书馆藏书架照片](https://www.loc.gov/pictures/item/2005681088/)用于研究排架密度与自然光衰减。
- [电影视效访谈](https://www.fxguide.com/fxfeatured/interstellar-inside-the-black-art/)用于研究实体空间、沿时间轴延伸的物件和遮挡。
- [Filament 材质与照明](https://google.github.io/filament/main/filament.html)和 [RealityKit 材质](https://developer.apple.com/documentation/realitykit/physicallybasedmaterial)用于研究物理材质属性。
- [灯塔透镜](https://www.nps.gov/caha/learn/historyculture/fresnellens.htm)与[馆藏浑天仪](https://collection.sciencemuseumgroup.org.uk/search/objects?q=armillary%20sphere)用于研究分馆展品结构。

## 书缝与架位光照

近景书脊的遮蔽图在本机根据相邻书的进深与弧面法线计算，只影响环境光。抽书时，书口后缘露出的灯槽长度决定局部反光强度。灯槽和反射光固定在层板上。此处是局部间接光近似，尚未模拟多次反射。

- [RealityKit 环境遮蔽](https://developer.apple.com/documentation/realitykit/physicallybasedmaterial/ambientocclusion-swift.property)和[实体材质](https://developer.apple.com/documentation/realitykit/applying-realistic-material-and-lighting-effects-to-entities)用于核对线性贴图语义。
- [聚光灯阴影](https://developer.apple.com/documentation/realitykit/spotlightcomponent/shadow/quality)与[光源半径](https://developer.apple.com/documentation/realitykit/spotlightcomponent/shadow/lightsize)用于核对半影支持。只有主光采用中档软阴影。
- [Filament 间接光](https://github.com/google/filament/blob/main/shaders/src/surface_light_indirect.fs)采用 [Apache 2.0](https://github.com/google/filament/blob/main/LICENSE)。仅参考环境光和直接光分别处理的思路，没有引入着色器源码。
