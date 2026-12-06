# Mathematical Visual Perception Dataset

[Browse the dataset](https://jayboynana.github.io/advanced-math-visual-perception/)

Version 1.0.0 contains 1,000 image pairs across four conditions, numbered `AVP0001` through `AVP1000`. Each pair includes two original images, one specified visual feature, and an English reference annotation. The labels incorporate Gemini's review of v0.10.1. [Audit report](AUDIT_AND_IMPROVEMENT_REPORT.md)

The historical ID mapping records the renumbering from v0.10.0 to v0.10.1. Version 1.0.0 uses the same ID range and updates the images at three IDs. [Historical ID mapping](pair_id_map.json)

| Condition | Pairs |
|---|---:|
| Numeric representation | 250 |
| Geometric markers | 250 |
| Symbolic roles | 250 |
| Graphical roles | 250 |

[Annotations](annotations.json) · [Model inputs](evaluation_inputs.jsonl) · [Reference labels](labels.jsonl) · [CSV](pairs_summary.csv)

Each model input includes two image references and the complete prompt for its visual feature. The five reference fields cover the binding, mathematical type, and meaning in each image, followed by the yes/no judgment and the rationale.

Sources include [MathVerse](https://huggingface.co/datasets/AI4Math/MathVerse), [MathVista](https://huggingface.co/datasets/AI4Math/MathVista), [MATH-VISION](https://huggingface.co/datasets/MathLLMs/MathVision), [MV-MATH](https://huggingface.co/datasets/PeijieWang/MV-MATH), [VisioMath](https://github.com/Nefefilibata/VisioMath), [DynaMath](https://huggingface.co/datasets/DynaMath/DynaMath_Sample), and [We-Math](https://huggingface.co/datasets/We-Math/We-Math).

The gallery fetches VisioMath images from the pinned official ZIP when they first appear on screen. The annotations identify the archive URL and each image's member path. The We-Math images are subject to the upstream noncommercial license. [Source records](sources/SOURCE_REGISTRY.json)

GitHub Pages serves this static gallery from the `main` branch root. After changing annotations, run `python scripts/render_minimal.py` and `python scripts/validate_pages.py`.
