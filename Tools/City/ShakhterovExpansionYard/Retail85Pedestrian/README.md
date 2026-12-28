# Retail85Pedestrian: воспроизводимая отдельная mesh-дельта

Модель и runtime geometry здесь независимы от прежнего квартального слоя. Готовые редактируемые .blend и .fbx — `Art/Blender/Retail85Pedestrian.*`. Исходные координаты порогов `placement.json`, точные native-ray points `native-support.json`, площадки киосков `north_landings_metadata.json`. Нет скачанных панорам или текстур Яндекс.

Для повторной генерации работайте с **копией** этого каталога, не на live-проекте. Нужны Python ≥3.10, NumPy, Shapely 2.1.2, Blender 5.3 (для иллюстрации PIL). Перед запуском укажите: `RETAIL85_BASE_DIR` — каталог ShakhterovExpansionYard с `work/helpers.py`, `work/yard_geometry.json` и `runtime/expansion14-world-triangles.json`; `RETAIL85_BASE_BYTES` — точный V3.1 RDS4 с SHA256 `98bc6810f59cb392137ee723bfd5ea7ddaa4c090f545330bc83289eddbf0fc0c` (64+ предыдущие runtime bytes недопустимы); `RETAIL85_PROJECT_BASE` — изолированный проект до V3.2, с исходными loader и editor (проверяются точные preimages). При желании `RETAIL85_KIOSK_META` может указывать на другой экземпляр тех же сохранённых exact-границ.

1. `python retail85_approaches.py` — расчёт, геометрия, connectivity и 42 точки.
2. `python draw.py candidate-plan.json candidate-plan.png` — схема.
3. `blender -b --python export_retail85.py` — .blend/.fbx и append 4 групп к baseline (62 прежние группы неизменны).
4. `python validate_and_stage.py` — независимая сериализованная QA и пакет в ./package. Не устанавливает проект.

Не применяйте повторно старый overlay к уже обновлённому файлу. Native Unity QA запускается через действующий редактор квартала и регрессивные проверки. Ограничения: точная геометрия пешеходных путей оценена по реальным внешним фотографиям и панораме, не топографическая съёмка.
