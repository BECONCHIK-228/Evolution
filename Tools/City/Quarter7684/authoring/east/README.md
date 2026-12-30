# East 76–84: реконструкция 84 / 84А / 82Б
Самодостаточный генератор с сохранёнными исходными KMC1-контурами и привязками. Не требует сети, доступа к проекту, временным каталогам автора или публичным фотографиям. Оригинальные численные источники и ручные решения находятся в source/houses.json, design.py и build.py; общий моделирующий код из Evolution Tools/City/QuarterEast зафиксирован в support/. Путь к собственному TTF с кириллицей можно указать через CITY_FONT: для пиксельного совпадения нужен Arial Black. Шрифт в пакет не копируется.
  
Из этого каталога (Pillow, NumPy + Python 3; Blender 5.3.1; точное имя исполняемого файла Blender зависит от ОС):
  
    mkdir -p models/textures reference
    python3 source/atlas.py
    python3 source/glass.py
    blender --background --python-exit-code 1 --python source/build.py
    blender --background --python-exit-code 1 --python source/verify.py -- --render
  
atlas.py/glass.py создают оригинальные PNG в models/textures; build.py записывает FBX и манифест рядом с этим README. Для повторной генерации одного здания после полной сборки можно задать EAST_ONLY=84, 84a или 82b. Для создания кадров создайте reference/ в рабочей копии. При переносе вместо пустых models/reference достаточно указанных подпапок и файлов исходника. В raw Blender-превью знаки зеркальны из-за требуемого native-параметра blenderModel=true и поворота осей; в Unity не разворачивать буквы вручную. Не переписывать общую сцену и материалы проекта при локальной генерации.
