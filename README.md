# Medieval Chaos — personaj istehsalı

7–8-ci əsr İngiltərəsində keçən cizgi seriyası üçün Blender → Three.js iş axını.
Personajlar Python skriptləri ilə qurulur, ona görə hər dəyişiklik təkrarlana bilir və versiyalanır.

## Vəziyyət

| Mərhələ | Personaj | Vəziyyət |
|---|---|---|
| 1. Dizayn | Edwin (oğlan) | 2D konsept təsdiqləndi, 3D prototip v002 |
| 2. Dizayn | At | gözləyir |
| 4. Dizayn | Şahzadə, kral | gözləyir |
| 5. Riq və üz sistemi | — | gözləyir |

## Struktur

```
characters/edwin/
  spec.json          daimi spesifikasiya: proporsiyalar, palitra, baş və gövdə kəsikləri, ifadələr
  build_edwin.py     modeli spesifikasiyadan qurur və .blend kimi saxlayır
  edwin_v00N.blend   işçi fayllar (hər versiya ayrıca)
  edwin_v00N.glb     Three.js üçün glTF 2.0 (v002-dən Draco sıxılması ilə, DRACOLoader lazımdır)
  previews/          son versiyanın təsdiq göstərmələri (köhnələri git tarixçəsindədir)
tools/
  render_previews.py Cycles CPU + Freestyle konturları ilə göstərmələr
  export_glb.py      GLB ixracı
```

## İşə salmaq

Blender 5.3.1 Python modulu kimi (`pip install bpy==5.3.1`) və ya Blender-in öz Python-u ilə:

```
python characters/edwin/build_edwin.py --expr neutral
python tools/render_previews.py all --samples 24
python tools/export_glb.py
```

## Qaydalar

- Proporsiya, saç, geyim və rənglər yalnız `spec.json` vasitəsilə dəyişir.
- Hər təsdiqlənmiş versiya yeni nömrə ilə saxlanır (`_v001`, `_v002`, ...).
- Ödənişli alət və ya asset istifadə olunmur.
