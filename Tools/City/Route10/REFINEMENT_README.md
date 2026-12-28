# Уточнения маршрута № 10 (29 декабря 2026)

Эта правка продолжает первоначальный полный маршрут № 10 и отдельный слой понижения русла Томи. Все исходные идентификаторы трамвайного контура, точки, поворотные кольца и кривые остаются прежними. На пересечениях с дорогами выравнивается рельсовая геометрия, обе колеи на проверенных отрезках используют одинаковое бетонное основание. Нативные редакторы проекта остаются применимы. Не изменяется авторская детализация участков друга.

18 уточнённых нативных дорожных профилей, 41 совпадающее соединение, локальные заполнения углов исходных дорог и устранение выступающих тротуаров/разметки только на известных пересечениях. Правая автодорога у Набережной проходит под галереей. Дополнительные StreetRevision исправляют короткие пешеходные подходы, светофоры, зебры и положение 6 посадочных площадок, не удаляя сохранённые версии.

## Воспроизведение
Используйте копию состояния **до этой корректировки**, содержащую начальный Route 10 и слой Томи. Все команды используют Python stdlib и пишут в указанный отдельный каталог. Не перезаписывайте редакторские изменения поверх новой рабочей версии без сравнения.

В `roads/refinement/manifest.json` сохранены точно проверенные профили и стыки, в `crossing_clearance_manifest.json` — геометрия локальной очистки с OSM идентификаторами. Команды (обозначим исходный корень через OLD, этот пакет через T, отдельный каталог через OUT):

```bash
python3 "$T/roads/refinement/refine_roads.py" --repo "$OLD" \
 --replay "$T/roads/refinement/manifest.json" \
 --baseline "$OLD/Game/Assets/City/ManualEdits.asset" \
 --base-script "$OLD/Game/Assets/Scripts/CityDetails.cs" \
 --road-generator "$T/roads/build_roads.py" --out "$OUT/roads" \
 --manifest "$OUT/road-manifest.json"
python3 "$T/roads/refinement/clearances.py" --replay "$T/roads/refinement/crossing_clearance_manifest.json" \
 --details "$OUT/roads/Game/Assets/Scripts/CityDetails.cs" \
 --chunk "$OLD/Game/Assets/Scripts/CityChunk.cs" --logovoe "$OLD/Game/Assets/Scripts/CityLogovoeRoad.cs" \
 --out "$OUT/clearance" --manifest "$OUT/clearance-manifest.json"
python3 "$T/prepare_crossings.py" "$OLD/Game/Assets/Resources/Kemerovo/TramNetwork.asset" \
 "$OLD/Game/Assets/Editor/Route10Data/Route10RailPlan.json" "$T/source/kmc_roads_near.json" \
 "$T/roads/road_manifest.json" "$T/roads/refinement/manifest.json" "$T/source/rail_road_crossings.json" \
 "$OUT/crossings.asset" "$OUT/crossings-plan.json" "$OUT/crossing-checks.json"
python3 "$T/harmonize_beds.py" "$OUT/crossings.asset" "$OUT/crossings-plan.json" \
 "$T/source/parallel_bedding_review.json" "$OUT/TramNetwork.asset" "$OUT/Route10RailPlan.json" "$OUT/harmonized-checks.json"
```

Повторное создание слоёв окружения описано в `streetscape/ACCESS_README.md` и `streetscape/PLATFORM_ALIGNMENT_README.md`. Источник дорожных и трамвайных координат: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0; локальные высоты, покрытия и ширины — игровая модель. Публичная поставка не содержит присланных пользователем снимков, спутниковых изображений, кешей, временных логов и необработанного широкого запроса POI. Измерения высот не представляют геодезическую съёмку.

`bash Tools/City/Route10/qa/run.sh` выполняет полный проход Edit и Play (включая явные отрицательные пробы на прежние дефекты). Подробности и фото-съёмка — в `qa/README.md`.
