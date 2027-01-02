# coding=utf-8
from helpers import getClientLanguage

language = getClientLanguage().lower()

__translate = {
    "uk": (
        "Мод безкоштовний і без реклами. Якщо він робить твою гру зручнішою — закинь автору на каву.",
        "Після кожного патчу мод не сам себе лагодить. Твоя підтримка допомагає тримати все в робочому стані.",
        "Якщо цей мод хоч раз виручив тебе в бою — можеш віддячити. Навіть дрібниця мотивує пиляти обнови далі.",
        "Нехай ВБР буде на твоєму боці! А якщо є бажання підтримати розвиток моду — ми завжди раді.",
        "Дякуємо тим, хто вже підтримав — саме завдяки вам проєкт досі живий і оновлюється."
    ),
    "ru": (
        "Мод бесплатный и без рекламы. Если он делает твою игру удобнее — закинь автору на кофе.",
        "После каждого патча мод не сам себя чинит. Твоя поддержка помогает держать всё в рабочем состоянии.",
        "Если этот мод хоть раз выручил тебя в бою — можешь отблагодарить. Даже мелочь мотивирует пилить обновы дальше.",
        "Пусть ВБР будет на твоей стороне! А если есть желание поддержать развитие мода — мы всегда рады.",
        "Спасибо тем, кто уже поддержал — именно благодаря вам проект всё ещё жив и обновляется."
    ),
    "pl": (
        "Mod jest darmowy i bez reklam. Jeśli ułatwia Ci grę — postaw autorowi kawę.",
        "Po każdym patchu mod sam się nie naprawia. Twoje wsparcie pomaga utrzymać go przy życiu.",
        "Jeśli ten mod choć raz uratował Ci skórę w bitwie — możesz się odwdzięczyć. Każda drobnostka motywuje do dalszej pracy.",
        "Niech RNG będzie po Twojej stronie! A jeśli chcesz wesprzeć rozwój moda — zawsze się ucieszymy.",
        "Dzięki wszystkim, którzy już wsparli projekt — to dzięki Wam mod wciąż działa i dostaje aktualizacje."
    ),
    "de": (
        "Die Mod ist kostenlos und werbefrei. Wenn sie dein Spiel angenehmer macht — spendier dem Autor einen Kaffee.",
        "Nach jedem Patch repariert sich die Mod nicht von selbst. Dein Support hält alles am Laufen.",
        "Wenn dir diese Mod im Gefecht schon mal geholfen hat — sag gern Danke. Auch Kleinigkeiten motivieren für weitere Updates.",
        "Möge das RNG auf deiner Seite sein! Und wenn du die Weiterentwicklung unterstützen willst, freuen wir uns.",
        "Danke an alle, die bereits unterstützt haben — wegen euch lebt das Projekt und bekommt weiter Updates."
    ),
    "en": (
        "This mod is free and ad-free. If it makes your game better, buy the author a coffee.",
        "After every patch, the mod doesn't fix itself. Your support keeps everything up and running.",
        "If this mod has ever helped you out in battle, feel free to say thanks. Even a small tip keeps updates coming.",
        "May RNG be on your side! If you'd like to support future development, we really appreciate it.",
        "Huge thanks to everyone who has already chipped in — you're the reason this mod is still alive and updated."
    )
}

MESSAGES = __translate.get(language, __translate["en"])
