# CLI — параметры командной строки

> Публичная копия требований к CLI (входит в репозиторий).
> Локальная папка `rules/` не отслеживается git; её `CMDLine.md` —
> короткий указатель на этот документ.

## Статус документа

Это не описание класса, а описание параметров командной строки.
Документ является единственным источником требований к CLI: синтаксис,
состав параметров, правила разбора, валидация, коды ошибок и формирование
имён выходных файлов. Локальные описания классов (`rules/VHAppCoreCfg.md`,
`rules/VHAppCore.md`) ссылаются сюда и не дублируют эти правила.

- Реализация: `VHAppCoreCfg::ParseArgs()` — `src/mods/vhappcorecfg/vhappcorecfg.cpp`.
- Библиотека разбора: `vhlibargs` (`VHArgsParser::VHCmdLineParser`),
  submodule `src/extmods/vhlibargs`, только для чтения.
- Точка вызова: `main.cpp` → `appcore.appcfg.ParseArgs(argc, argv)`.

## Синтаксис

```text
pushk2scn1svg -fname <source-file> [-wndsz <2..256>] [-outfolder <folder>] [--version]
```

Параметры передаются парами `-ключ значение`. Значение должно идти
следующим аргументом; форма `-ключ=значение` не поддерживается.
Порядок параметров произвольный. Опция `--version` значения не требует.

## Параметры

| Ключ | Тип `vhlibargs` | Обязательный | По умолчанию | Описание (`ShowUsage`) | Поле `VHAppCoreCfg` |
|---|---|---|---|---|---|
| `-fname` | `VHCLIArgStr` | да | — (пусто) | `Source file` | `fnameSource` |
| `-wndsz` | `VHCLIArgInt` | нет | `128`, диапазон `2..256` | `Window size` | `subsize` |
| `-outfolder` | `VHCLIArgStr` | нет | пусто = текущая рабочая папка | `Output Files folder` | `dirOutput` |
| `--version` | `VHCLIArgOpt` | нет | `false` | `Application version` | — (печатает версию и `exit(0)`) |

Имя приложения в usage: `pushk2scn1svg`; описание:
`scan filter tool. V0.2.0`. Полная первая строка usage:
`` `pushk2scn1svg` scan filter tool. V0.2.0 ``.
Версия `V0.2.0` берётся из `APP_VERSION`, который генерируется из
`PROJECT_VERSION` в `CMakeLists.txt` (шаблон
`src/mods/vhappcorecfg/app_version.hpp.in`).

### `-fname`

Путь к исходному бинарному файлу. Должен быть непустым и указывать на
существующий **обычный файл**: проверка выполняется через
`std::filesystem::is_regular_file`, поэтому каталоги и специальные файлы
(устройства, FIFO и т.п.) не принимаются. Тип `VHCLIArgStr`, а не
`VHCLIArgFile`: ограничение `vhlibargs` на символы `< > % * ? :`
не применяется, допустимость пути определяет файловая система.

Размер исходного файла ограничен сверху: не более
`VHSrcDataArray::MAX_SOURCE_SIZE` = **65 536 байт (64 КиБ)**. Ограничение
равно размеру битового набора `VHKeyFingerPrint::MAX_RANGE` (позиции хранятся
в `size_t`, поэтому 16-битного потолка больше нет).
Файл большего размера отвергается в `ParseArgs` до создания папки вывода;
та же проверка повторяется в `VHSrcDataArray::LoadSource`.

### `-wndsz`

Размер окна сканирования в байтах: целое число `2..256`, по умолчанию `128`.
Формат и диапазон проверяет сам парсер (`VHCLIArgInt`): значение
разбирается через `std::from_chars` внутри `vhlibargs` — завершающие
символы (`2x`), нечисловые значения (`abc`) и переполнение `int`
отвергаются, после чего проверяется диапазон `min..max`. Отдельной
предварительной проверки в `ParseArgs` нет. В текущей реализации значение
используется как **минимальный допустимый размер исходного файла**
(`VHSrcDataArray::LoadSource`); на размеры блоков WND-документа не
влияет — они жёстко заданы в `VHDocWnd` (`64 << row`).

### `-outfolder`

Папка для трёх выходных SVG-файлов. Пустое значение (параметр не задан)
означает текущую рабочую папку — поведение по умолчанию. Если папка не
существует, она создаётся автоматически вместе со всеми недостающими
родительскими каталогами (`VHFSYS::CreateNestedDir`), например
`results/test2/latest`. Если создать папку не удалось (нет прав, путь
занят файлом и т.п.), `ParseArgs` завершается ошибкой; исключения
`std::filesystem` при создании перехватываются и также превращаются
в ошибку. Принимаются относительные и абсолютные пути; завершающий
разделитель пути допускается (на POSIX — `/`, на Windows — `/` или `\`).
Тип `VHCLIArgStr` — ограничения на символы, как у `-fname`,
не применяются.

## Правила разбора (`vhlibargs`)

- Аргументы вида `-ключ` распознаются по префиксу `-`; значение — следующий
  аргумент командной строки.
- Неизвестный ключ → `Invalid key: <key>` и ошибка (код `1`).
- Повторный ключ → `Dublicated key: <key>` и ошибка (код `1`).
- Ключ без значения в конце строки → `key passed without param` (код `1`).
- Аргументы без префикса `-` (позиционные) собираются парсером, но
  `ParseArgs` их не читает и не отвергает.
- Если аргументов нет вообще (`argc < 2`), `ParseArgs` сам печатает usage
  один раз и завершает процесс с кодом `0` (вывод справки, как `--version`);
  `ParseCommandLine` в этом случае не вызывается.
- `--version` — опция (`VHCLIArgOpt`), значение не требуется. Если опция
  присутствует, `ParseArgs` печатает `APP_VERSION` и завершает процесс
  с кодом `0`.
- Для `-wndsz` (`VHCLIArgInt`) значение разбирает сам `vhlibargs`:
  `std::from_chars` (токен целиком, без завершающих символов, без
  переполнения `int`), затем проверяется диапазон `2..256`. Неверное
  значение печатается как `Invalid parameter value for key -wndsz` вместе
  с `Error processing argv '<value>'`, после чего `ParseArgs` возвращает
  `Error parsing command line` (код `1`). Отдельной предварительной
  проверки в `ParseArgs` нет.
- `ParseCommandLine` объявлен `noexcept` и сам перехватывает исключения,
  поэтому `ParseArgs` не содержит `try/catch` вокруг разбора.

## Валидация и коды ошибок

`VHAppCoreCfg::ParseArgs` возвращает:

| Проверка | Сообщение | Код `ParseArgs` |
|---|---|---|
| Ошибка синтаксиса/разбора `vhlibargs` | `Error parsing command line` | `1` |
| `-wndsz` не является десятичным целым, переполняет `int` или выходит за `2..256` | `Invalid parameter value for key -wndsz` + `Error processing argv '<value>'`, затем `Error parsing command line` | `1` |
| Пустой `-fname` | `Parse args issue` + usage | `1` |
| `-fname` не существует, это каталог или специальный файл | `Wrong input file <path>` | `3` |
| Размер `-fname` больше `MAX_SOURCE_SIZE` (65 536) | `Source file too large <path> (max 65536 bytes)` | `5` |
| `-outfolder` не удалось создать (нет прав, путь занят файлом и т.п.) | `Can't create output folder <path>` | `4` |

`main.cpp` на любую ошибку `ParseArgs` возвращает `verror(1)`, поэтому код
завершения процесса для всех ошибок CLI — `1`; коды `3`/`4`/`5` доступны
только как результат самого метода. Если файл вырос между `ParseArgs` и
загрузкой, `VHSrcDataArray::LoadSource` повторно отвергает его с сообщением
`File too large <path> (max 65536 bytes)`, и `main` завершается с кодом `3`.

## Формирование имён выходных файлов

Базовое имя берётся из имени исходного файла без пути:
`base = std::filesystem::path(fnameSource).filename()` (расширение
сохраняется).

```text
<out>       = dirOutput пусто ? base : <dirOutput>/<base>
fnameWND    = <out>_wnd.svg
fnameDNAAbs = <out>_dna_abs.svg
fnameDNARel = <out>_dna_rel.svg
```

Пример: для `data/backobjs_recombo.cells` и `-outfolder out` получаются
`out/backobjs_recombo.cells_wnd.svg`,
`out/backobjs_recombo.cells_dna_abs.svg`,
`out/backobjs_recombo.cells_dna_rel.svg`.

## Примеры

```sh
# Все три SVG в текущую рабочую папку (по умолчанию)
./build/pushk2scn1svg -fname data/backobjs_recombo.cells

# Другое окно сканирования
./build/pushk2scn1svg -fname data/backobjs_recombo.cells -wndsz 64

# Выходные файлы в отдельную существующую папку
./build/pushk2scn1svg -fname data/backobjs_recombo.cells -outfolder out
```

## Связь с классами и `main`

- `VHAppCoreCfg` (`src/mods/vhappcorecfg/`) — реализует разбор и хранит
  результат в полях `fnameSource`, `fnameWND`, `fnameDNAAbs`, `fnameDNARel`,
  `dirOutput`, `subsize`.
- `VHAppCore` вызывает `appcfg.ParseArgs(argc, argv)` до `LoadSource()`.
- `main.cpp` передаёт `argc/argv` и преобразует ошибку в код возврата `1`.

## История переноса

- Изначально разбор командной строки был свободной функцией
  `verr ParseArgs(int argc, char *argv[], VHAppCore &appcfg)` в модуле
  `src/mods/cmdline/`. После переноса в `VHAppCoreCfg::ParseArgs` папка
  `cmdline/` удалена.
- Параметр `-outfolder` добавлен вместе с полем `dirOutput`; до этого
  выходные файлы всегда создавались в текущей рабочей папке.
- Детали CLI перенесены сюда из `VHAppCoreCfg.md` и `VHAppCore.md`;
  в описаниях классов остались только ссылки. Корневой `README.md`
  содержит краткую справку и синхронизирован с этим документом.
- Документ перенесён из локальной папки `rules/` в `docs/`, чтобы свежий
  клон репозитория содержал контракт CLI.

## Автоматическая проверка

Требования этого документа проверяются скриптом `tests/test_cli_smoke.py`
(цель CMake `cli_smoke`, тест `ctest -R cli_smoke`): коды выхода для всех
сценариев, наличие и целостность трёх SVG, соответствие `--version`
значению `PROJECT_VERSION`, независимость WND-документа от `-wndsz`.
Результаты пишутся в `tmp/test-run/SUMMARY.md`. В GitHub Actions тот же
тест запускается для gcc/clang в Debug и Release (`.github/workflows/ci.yml`).
