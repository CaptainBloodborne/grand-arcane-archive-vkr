# Grand Arcane Archive

## Запуск игры

Используйте Godot 4.8 (Forward Plus). Этот репозиторий содержит исходный код проекта. 3D-модели, исходные файлы Blender, текстуры и материалы для проверки результатов хранятся отдельно и исключены из Git. В существующих локальных копиях проекта эти файлы уже присутствуют. После клонирования репозитория с GitHub запустить игру можно только после восстановления ресурсов.

Восстановите файлы, перечисленные в [`local-assets.txt`](local-assets.txt), из полного комплекта ресурсов, сохранив их относительные пути. Для основной игры необходимы как минимум ресурсы из `assets/production/`. Для предварительных сцен и их тестов также необходимы ресурсы из `staging/`. Например, в Linux из корневого каталога клонированного репозитория можно скопировать весь комплект ресурсов, не перезаписывая исходные файлы, отслеживаемые Git:

```sh
rsync -a --files-from=local-assets.txt /path/to/complete/project/ ./
```

Храните отдельную резервную копию этих файлов, поскольку они не сохраняются на GitHub. Обновляйте `local-assets.txt` при добавлении или удалении необходимых проекту ресурсов, исключённых из Git. После восстановления ресурсов выполните:

```sh
godot --headless --recovery-mode --editor --path . --import
godot --path .
```

Нажмите кнопку Play на экране `scenes/title.tscn`. Сцена `scenes/main.tscn` содержит утверждённую версию главного зала, а `scenes/end.tscn` позволяет начать игру заново или вернуться назад. Ни одна проверочная сцена не заменяет этот основной сценарий прохождения игры.

## Поиск моделей

[Каталог ресурсов и результаты проверки](docs/asset-index.md) · [Исходные пути](docs/path-map.tsv) · [Решения по включению ресурсов в игру](docs/production_status.md).

Готовые игровые ресурсы находятся в `assets/production/`, а исходные файлы — в `assets/source/`. Просматривайте исходные файлы непосредственно на диске: файл `.gdignore` скрывает этот каталог от Godot, а прямой импорт файлов Blender отключён. Каталог `staging/` остаётся видимым в Godot, но исключён из обоих профилей экспорта игры.

## Запуск проверочных сцен

Откройте любую из перечисленных ниже сцен в Godot и нажмите F6 либо запустите нужную сцену отдельно с помощью соответствующей команды:

```sh
godot --path . res://staging/gameplay/sorting/apothecary_sorting.tscn
godot --path . res://staging/gameplay/fire/fire_apothecary.tscn
godot --path . res://staging/gameplay/preview/fire_apothecary_preview.tscn
godot --path . res://staging/containers/weapon_rack/weapon_rack_hall_review.tscn
godot --path . res://staging/containers/weapon_rack/weapon_rack_art_demo.tscn
godot --path . res://staging/items/potions/potion_sorting_corner.tscn
```

## Запуск тестов

После импорта ресурсов выполните следующие команды из корневого каталога репозитория:

```sh
python3 tests/check_paths.py
python3 tools/art/check_shop_exports.py
godot --headless --path . res://tests/smoke.tscn
for test in tests/check_{grand_hall,production_fire,level_sandbox,apothecary,apothecary_sorting,fire_apothecary,placement_preview,potion_sorting,shop_preview,weapon_rack}.gd tools/check_{expanded_layout,stair_routes,meridian_wall,sandbox_routes}.gd tools/godot/validate_arcane_cuirass.gd; do
  godot --headless --path . --fixed-fps 60 --script "$test" || exit 1
done
godot --headless --path . --fixed-fps 60 --script tools/check_meridian_nexus_stage6_1.gd -- --compact
```

Используйте Bash для раскрытия выражений в фигурных скобках (brace expansion). Проверяйте результаты выполнения проверок (assert), выводимые в консоль, а не только код завершения процесса.
