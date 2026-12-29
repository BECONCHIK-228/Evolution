# Разделение отрисовки и игровой физики: холодная активация 36 детализированных зданий
29.12.2026, Unity 6000.3.31f1 / Mac Metal. Отдельная лабораторная копия, реальные 36 неизменяемых prefab из ManualEdits + Friendship resources, точные placement transforms, 1024 Transform, 972 Renderer (925 enabled), 557 Collider (557 enabled). Все Collider в этой выборке — MeshCollider, nonconvex, cooking flags 30, 47 readable, суммарно 1 428 247 triangles. Source asset GUID/local IDs, mesh/material/flags и данные размещения неизменны. Нет NPC, игровая сцена/ассеты live не изменялись. Восемь свежих Play mode процессов, последовательность A1 B1 C1 D1 D2 C2 B2 A2, одинаковые исходники, искусственная пустая тестовая сцена и реальные заданные освещение/камера URP 1280×720, без боевой нагрузки всей карты.

## Холодное время, мс
A: исходный root с исходными renderer и collider.
B: только исходно enabled collider отключено под inactive root до активации; renderer неизменен.
C: только исходно enabled renderer отключено; collider неизменен.
D: оба набора временно отключены.
После первоначальной активации все исходные компоненты восстановлены по дому; изначально disabled renderer не включались.

| Вариант | Round 1 activate root | Round 2 activate root | Subsequent initial Physics.SyncTransforms |
|---|---:|---:|---:|
| A всё включено | 349,585 | 365,584 | 0,231 / 0,227 |
| B только collider off | 0,446 | 0,433 | 0,158 / 0,151 |
| C только renderer off | 348,071 | 344,473 | 0,236 / 0,255 |
| D оба off | 0,313 | 0,309 | 0,138 / 0,146 |

Отключение collider под inactive root стоит .18–.19ms. Вывод: >99,8% холодного времени SetActive в этой выборке связано с активацией физики (combined cooking/registration, не измерена внутренняя доля каждой подсистемы PhysX). Отключение renderer не устраняет рывок. Physics.SyncTransforms сам по себе очень дешёв.

В B вернуть исходные 557 collider по домам стоит 351,829 / 350,477ms суммарно; максимум одна группа дома 64,834 / 63,834ms; SyncTransforms по всем группам .038 / .048ms. D аналогично 350,185 / 345,158ms суммарно, максимум 64,202 / 64,050ms. Возвращение исходных Renderer .24–.28ms суммарно, максимум группы .038–.050ms. Значит физические задачи нужно распределять с бюджетом и ближайшим приоритетом, а не создавать весь набор одним кадром или даже массивным этапом дома; некоторые legacy отдельные collider всё равно дороги.

## Независимая первая отрисовка
Нативный Camera.Render + 1-pixel AsyncGPUReadback. A first full submit 415,639 /430,745ms и readback wait 59,915/66,047ms; B при collision off близко: 415,216/432,226 +56,242/57,942. C/D first blank (render off) submit 166–172ms, wait2–3ms; subsequent full после восстановления renderer submit251–272ms, wait48–62ms. То есть первый graphics shader/material/mesh touch/driver submit — отдельная cold работа, которую отключение физики не устраняет. Warm A submit4,79/4,82 + readback12,84/9,99. Эти цифры не FPS игры; кто именно внутри shader compilation, material/mesh upload, graphics backend занял часть submit, отдельно не профилировалось. Driver allocated memory на старте 328871073 B, после первого полного изображения 472511001 B (+143639928 B) во всех вариантах; blank camera только +772 B. Для дальнейшей оптимизации graphics требуется отдельный shader/GPU warmup-пилот без ограничения качества.

## Память и проверка
A Unity tracked allocated при activation увеличилась ~60,87 MB, B ~17,20 MB (отложенная физика уменьшает initial allocated примерно на 43,7 MB); после полного восстановления collider объёмы сравнялись в пределах шума. Mono used одинакового порядка, GC0 не увеличивается в измеряемом интервале (абсолютное значение коллекций накоплено Editor). RSS между свежими process стартует по-разному и не считается доказательством самостоятельного сокращения. Graphics driver allocation при полном изображении одинаковая, независимо от collider.

Все 8 HOUSE_ACTIVATION_LAB_PASS; исходная и восстановленная hierarchy/material/LOD/collider signatures совпали SHA256 e64d9c8e48f187e33667664e54f50f3d9bd9387bcb93a85cb02df335ce760bc4. 557 точечных collider.Raycast сверху каждым оригинальным мешем дают 294 hits /263 misses; все 8 результатов совпали SHA256 2c143ea7b2e21392465b2ab788aae1f257a9764e3297ff4b7c027a8620d70294. Все восстановленные кадры 1280×720 различаются от A1 максимум 1/255 на канал (сам A2 тоже имеет разницу 1/255). B1 initial render при выключенных collider визуально соответствует A. Ошибка индексации Unity Editor Search в нескольких стартах относится к QuickSearch, не к эксперименту; нативные маркеры PASS присутствуют.

## Owner policy — диагностическая классификация для интегратора, не автоматический allowlist
A1-cooking-corrected.csv содержит точные ID дома, node path, flags, mesh asset GUID/local ID, triangle count. A1-house-collider-budget.csv: 191090321408 (#68) 52 collider/270598 tris/64,83ms; 350955214848 (#Raduga mall)236/204551/46,91; 89918213120 (#68А)45/146388/35,66; 89918258176 (#95)7/140208/34,69 (один S95_Lettering 74184 tris); 89918229504 (#97)11/126874/30,69; 100378260480 mall22/113944/28,04. Одно комбинированное legacy здание 250540818432 64425 tris/18,98ms. Legacy collider mesh нередко равен визуальной сетке, даже у букв; не считать все такие меши малой физикой. Не отключать источник retail/mall/yard/public roads/tram/bridge/unknown или произвольный MeshCollider только по типу. Collision cooking options и convex не менять; авторские выключенные компоненты сохранять.

Reviewed-legacy-facade-candidates.csv — 30 диагностических кандидатов, 513092 tris (35,9% collision tri), только exact static structure groups четырёх домов, вручную сверенных с исходными генераторами в Tools/City: #68 S68_Avenue/Courtyard/EndWalls/BowTowers/Lettering, #68A explicit ExteriorWall/CourtyardWall, ExteriorGlazing_1..5, FlatGlazing_1..5, Stairwell_1..5, Lettering; #95 Avenue/Courtyard/Lettering/Shell; #97 Avenue/Lettering/Shell. На mixed paths Promenade, Yard, Lane, Garden, Walks, PassagePaving, ramp, retail и unknown не распространять. Требуется дополнительно точный source prefab owner и ближайший к реальной опоре AABB, near force restore BEFORE arrival, гистерезис, быстрый разворот/телепорт/трамвай и тест физических лучей; не ограничиваться расстоянием центра дома. Даже одна большая готовая legacy сетка может стоить >10 мс. Полный нативный бюджет и region tests — у planner/integrator.

Сохранить оригинальные геометрию, LOD, материалы, вывески и MeshCollider. Эмпирическая физика-дистанция обоснована для действительно статичных, подтверждённых и далеко расположенных владельцев, но этот лабораторный отчёт не является доказательством корректности любой runtime distance policy. Никаких изменений live.
