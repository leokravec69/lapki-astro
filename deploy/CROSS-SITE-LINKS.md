# Ссылки «Луна сегодня» с трёх сайтов

**Статус:** 18.12.2026 ссылки добавлены на живые lapkidoc.ru, lapkidog.ru и lapkicat.ru (в шапку; на Cat — на всех HTML-страницах сайта). Пункт меню «Луна» ведёт на главную гороскопа: https://astro.lapkidoc.ru/.

## Базовые ссылки

- Главная гороскопа: `https://astro.lapkidoc.ru/`
- Луна сегодня: `https://astro.lapkidoc.ru/luna/`
- API: `https://astro.lapkidoc.ru/api/moon/today`

## lapkidoc.ru

В шапку/меню:

```html
<a href="https://astro.lapkidoc.ru/luna/">Луна сегодня</a>
```

В карточке гороскопа/на главной:

```html
<a class="button" href="https://astro.lapkidoc.ru/luna/">Луна сегодня →</a>
<a class="button" href="https://astro.lapkidoc.ru/">Личный гороскоп →</a>
```

## lapkidog.ru

В меню или блоке «Собаки»:

```html
<a href="https://astro.lapkidoc.ru/luna/">Луна сегодня</a>
```

## lapkicat.ru

В меню или блоке «Кошки»:

```html
<a href="https://astro.lapkidoc.ru/luna/">Луна сегодня</a>
```

## Правила

- не делать три копии лунного календаря — один сервис, три входа;
- не передавать кличку/дату в URL;
- не обещать асцендент/дома без времени;
- на странице `luna` есть ссылка на личный расчёт — не дублировать форму на каждом сайте;
- после вставки проверить мобильное меню и axe на всех трёх сайтах.
