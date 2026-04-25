# Публикация в Streamlit Community Cloud (GitHub + Deploy)

Ниже — точные шаги, чтобы сделать приложение общедоступным по постоянной ссылке.

## Что публикуем

В проекте есть 2 Streamlit-приложения:

- [`app.py`](app.py) — тренажёр финансовой грамотности.
- [`finance_diary_app.py`](finance_diary_app.py) — отдельный финансовый ежедневник с выгрузкой в PDF.

Можно опубликовать оба как **два отдельных веб-приложения** из одного репозитория.

---

## 1) Подготовить репозиторий на GitHub

### Вариант A — через сайт GitHub

1. Откройте GitHub и создайте новый репозиторий (например, `finance-apps`).
2. Загрузите в него файлы:
   - [`app.py`](app.py)
   - [`finance_diary_app.py`](finance_diary_app.py)
   - [`scenarios.json`](scenarios.json)
   - [`requirements.txt`](requirements.txt)
   - [`DEPLOY.md`](DEPLOY.md)
3. Файлы [`progress.json`](progress.json) и `finance_diary.json` можно не загружать (они будут созданы/обновляться в рантайме).

### Вариант B — через команды Git (Windows cmd)

В терминале из папки проекта `c:/Users/Kovshiki/Desktop/ИИ`:

```bat
git init
git add .
git commit -m "Initial commit: trainer + diary app"
git branch -M main
git remote add origin https://github.com/<ВАШ_ЛОГИН>/<ИМЯ_РЕПО>.git
git push -u origin main
```

---

## 2) Деплой в Streamlit Community Cloud

1. Откройте https://share.streamlit.io
2. Войдите через GitHub.
3. Нажмите **Create app**.
4. Заполните:
   - **Repository**: ваш репозиторий
   - **Branch**: `main`
   - **Main file path**: 
     - для тренажёра: `app.py`
     - для ежедневника: `finance_diary_app.py`
5. Нажмите **Deploy**.

Повторите шаги для второго файла, чтобы получить вторую ссылку.

Пример итоговых URL:

- `https://finance-trainer.streamlit.app`
- `https://finance-diary.streamlit.app`

---

## 3) Важная настройка зависимостей

В [`requirements.txt`](requirements.txt) должны быть минимум:

```txt
streamlit>=1.32
reportlab>=4.0
```

`reportlab` нужен для PDF-выгрузки в [`finance_diary_app.py`](finance_diary_app.py).

---

## 4) Как обновлять сайт после публикации

1. Вносите изменения локально.
2. Отправляйте изменения в GitHub:

```bat
git add .
git commit -m "Update app"
git push
```

3. Streamlit Cloud автоматически подхватит обновления и перезапустит приложение.

---

## 5) Ограничение бесплатного облака

Локальные файлы в облаке (например, [`progress.json`](progress.json) и `finance_diary.json`) могут быть непостоянными.

Поэтому в ежедневнике реализована выгрузка результата в PDF через интерфейс [`finance_diary_app.py`](finance_diary_app.py), чтобы пользователь мог сохранить данные у себя.

